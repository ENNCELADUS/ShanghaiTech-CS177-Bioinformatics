from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset
from torchvision import transforms


@dataclass
class LabeledData:
    images: np.ndarray
    labels: np.ndarray
    sample_ids: np.ndarray
    class_names: list[str]


@dataclass
class HiddenData:
    images: np.ndarray
    sample_ids: np.ndarray
    class_names: list[str]


class NPImageDataset(Dataset):
    def __init__(
        self,
        images: np.ndarray,
        labels: np.ndarray | None,
        sample_ids: np.ndarray,
        transform: transforms.Compose,
    ) -> None:
        self.images = images
        self.labels = labels
        self.sample_ids = sample_ids
        self.transform = transform

    def __len__(self) -> int:
        return int(self.images.shape[0])

    def __getitem__(self, index: int) -> dict[str, torch.Tensor | int]:
        image = self.images[index]
        tensor = self.transform(image)

        item: dict[str, torch.Tensor | int] = {
            "image": tensor,
            "sample_id": int(self.sample_ids[index]),
        }
        if self.labels is not None:
            item["label"] = int(self.labels[index])
        return item


def load_labeled_data(path: str | Path) -> LabeledData:
    data = np.load(Path(path))
    return LabeledData(
        images=data["labeled_images"],
        labels=data["labeled_labels"].astype(np.int64),
        sample_ids=data["labeled_sample_ids"].astype(np.int64),
        class_names=data["class_names"].tolist(),
    )


def load_hidden_data(path: str | Path) -> HiddenData:
    data = np.load(Path(path))
    return HiddenData(
        images=data["hidden_test_images"],
        sample_ids=data["hidden_test_sample_ids"].astype(np.int64),
        class_names=data["class_names"].tolist(),
    )


def make_stratified_split(labels: np.ndarray, val_ratio: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    indices = np.arange(labels.shape[0])
    train_idx, val_idx = train_test_split(
        indices,
        test_size=val_ratio,
        random_state=seed,
        stratify=labels,
    )
    return np.sort(train_idx), np.sort(val_idx)


def compute_channel_stats(images: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    image_float = images.astype(np.float32) / 255.0
    mean = image_float.mean(axis=(0, 1, 2))
    std = image_float.std(axis=(0, 1, 2))
    std = np.clip(std, 1e-6, None)
    return mean.astype(np.float32), std.astype(np.float32)


def build_transforms(mean: np.ndarray, std: np.ndarray, augmentation: dict[str, float]) -> tuple[transforms.Compose, transforms.Compose]:
    normalize = transforms.Normalize(mean=mean.tolist(), std=std.tolist())
    train_transform = transforms.Compose(
        [
            transforms.ToTensor(),
            transforms.ColorJitter(
                brightness=float(augmentation["brightness"]),
                contrast=float(augmentation["contrast"]),
                saturation=float(augmentation["saturation"]),
            ),
            transforms.RandomHorizontalFlip(p=float(augmentation["horizontal_flip"])),
            transforms.RandomVerticalFlip(p=float(augmentation["vertical_flip"])),
            transforms.RandomAffine(
                degrees=float(augmentation["rotation_degrees"]),
                translate=(float(augmentation["translate"]), float(augmentation["translate"])),
                scale=(float(augmentation["scale_min"]), float(augmentation["scale_max"])),
                shear=float(augmentation["shear_degrees"]),
            ),
            normalize,
            transforms.RandomErasing(
                p=float(augmentation["random_erasing_p"]),
                scale=(float(augmentation["erase_scale_min"]), float(augmentation["erase_scale_max"])),
                ratio=(0.5, 1.8),
                value="random",
            ),
        ]
    )
    eval_transform = transforms.Compose([transforms.ToTensor(), normalize])
    return train_transform, eval_transform


def compute_class_weights(labels: np.ndarray, num_classes: int) -> torch.Tensor:
    counts = np.bincount(labels, minlength=num_classes).astype(np.float32)
    weights = counts.sum() / np.maximum(counts, 1.0)
    weights = weights / weights.mean()
    return torch.tensor(weights, dtype=torch.float32)
