from __future__ import annotations

import random
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader
from tqdm.auto import tqdm

from .artifacts import export_predictions, plot_training_curve, save_json, save_train_log
from .config import load_config, resolve_path
from .data import (
    NPImageDataset,
    build_transforms,
    compute_channel_stats,
    compute_class_weights,
    load_hidden_data,
    load_labeled_data,
    make_stratified_split,
)
from .model import SmallResNet


@dataclass
class BestCheckpoint:
    epoch: int
    val_acc: float
    val_loss: float
    state_dict: dict[str, torch.Tensor]


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def get_device(preference: str) -> torch.device:
    preference = preference.lower()
    if preference == "cuda" and torch.cuda.is_available():
        return torch.device("cuda")
    if preference == "mps" and torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def collate_batch(batch: list[dict[str, Any]]) -> dict[str, torch.Tensor]:
    images = torch.stack([item["image"] for item in batch])
    sample_ids = torch.tensor([item["sample_id"] for item in batch], dtype=torch.long)
    payload: dict[str, torch.Tensor] = {"image": images, "sample_id": sample_ids}
    if "label" in batch[0]:
        payload["label"] = torch.tensor([item["label"] for item in batch], dtype=torch.long)
    return payload


def accuracy_from_logits(logits: torch.Tensor, labels: torch.Tensor) -> float:
    predictions = logits.argmax(dim=1)
    return float((predictions == labels).float().mean().item())


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None,
    epoch: int,
    total_epochs: int,
    stage_name: str,
) -> tuple[float, float]:
    training = optimizer is not None
    model.train(training)

    total_loss = 0.0
    total_correct = 0
    total_examples = 0

    progress = tqdm(
        loader,
        desc=f"{stage_name} epoch {epoch}/{total_epochs}",
        leave=False,
        dynamic_ncols=True,
    )
    for batch in progress:
        images = batch["image"].to(device)
        labels = batch["label"].to(device)

        if training:
            optimizer.zero_grad(set_to_none=True)

        logits = model(images)
        loss = criterion(logits, labels)

        if training:
            loss.backward()
            optimizer.step()

        batch_size = int(labels.shape[0])
        total_loss += float(loss.item()) * batch_size
        total_correct += int((logits.argmax(dim=1) == labels).sum().item())
        total_examples += batch_size
        progress.set_postfix(
            loss=f"{(total_loss / total_examples):.4f}",
            acc=f"{(total_correct / total_examples):.4f}",
        )

    return total_loss / total_examples, total_correct / total_examples


def predict_labels(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[list[int], list[int]]:
    model.eval()
    sample_ids: list[int] = []
    predictions: list[int] = []
    with torch.no_grad():
        for batch in loader:
            images = batch["image"].to(device)
            logits = model(images)
            pred = logits.argmax(dim=1).cpu().tolist()
            sample_ids.extend(batch["sample_id"].cpu().tolist())
            predictions.extend(pred)
    return sample_ids, predictions


def build_model(config: dict[str, Any], num_classes: int) -> SmallResNet:
    model_config = config["model"]
    return SmallResNet(
        stem_channels=int(model_config["stem_channels"]),
        stage_channels=[int(value) for value in model_config["stage_channels"]],
        blocks_per_stage=[int(value) for value in model_config["blocks_per_stage"]],
        dropout=float(model_config["dropout"]),
        num_classes=num_classes,
    )


def is_better_candidate(candidate_acc: float, candidate_loss: float, best: BestCheckpoint | None) -> bool:
    if best is None:
        return True
    if candidate_acc > best.val_acc:
        return True
    if np.isclose(candidate_acc, best.val_acc) and candidate_loss < best.val_loss:
        return True
    return False


def make_loader(dataset: NPImageDataset, batch_size: int, shuffle: bool, num_workers: int) -> DataLoader:
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        collate_fn=collate_batch,
    )


def train_validation_run(config: dict[str, Any], run_dir: Path) -> tuple[pd.DataFrame, dict[str, Any], BestCheckpoint, np.ndarray, np.ndarray]:
    labeled = load_labeled_data(resolve_path(config, config["data"]["labeled_npz"]))
    train_idx, val_idx = make_stratified_split(
        labels=labeled.labels,
        val_ratio=float(config["split"]["val_ratio"]),
        seed=int(config["seed"]),
    )

    train_images = labeled.images[train_idx]
    train_labels = labeled.labels[train_idx]
    train_ids = labeled.sample_ids[train_idx]
    val_images = labeled.images[val_idx]
    val_labels = labeled.labels[val_idx]
    val_ids = labeled.sample_ids[val_idx]

    mean, std = compute_channel_stats(train_images)
    train_transform, eval_transform = build_transforms(mean, std, config["augmentation"])

    train_dataset = NPImageDataset(train_images, train_labels, train_ids, train_transform)
    val_dataset = NPImageDataset(val_images, val_labels, val_ids, eval_transform)

    training_cfg = config["training"]
    batch_size = int(training_cfg["batch_size"])
    num_workers = int(training_cfg["num_workers"])
    train_loader = make_loader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=num_workers)
    val_loader = make_loader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=num_workers)

    device = get_device(config["device"]["preference"])
    model = build_model(config, num_classes=len(labeled.class_names)).to(device)
    class_weights = None
    if bool(training_cfg["use_class_weights"]):
        class_weights = compute_class_weights(train_labels, len(labeled.class_names)).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = AdamW(model.parameters(), lr=float(training_cfg["lr"]), weight_decay=float(training_cfg["weight_decay"]))
    scheduler = ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=2)

    history_rows: list[dict[str, Any]] = []
    best: BestCheckpoint | None = None
    epochs_without_improvement = 0
    best_checkpoint_path = run_dir / "best_validation_checkpoint.pt"
    total_epochs = int(training_cfg["epochs"])
    epoch_progress = tqdm(
        range(1, total_epochs + 1),
        desc="validation training",
        dynamic_ncols=True,
    )

    for epoch in epoch_progress:
        train_loss, train_acc = run_epoch(
            model,
            train_loader,
            criterion,
            device,
            optimizer,
            epoch=epoch,
            total_epochs=total_epochs,
            stage_name="train",
        )
        val_loss, val_acc = run_epoch(
            model,
            val_loader,
            criterion,
            device,
            optimizer=None,
            epoch=epoch,
            total_epochs=total_epochs,
            stage_name="val",
        )
        scheduler.step(val_loss)

        is_best = is_better_candidate(val_acc, val_loss, best)
        if is_best:
            best = BestCheckpoint(
                epoch=epoch,
                val_acc=val_acc,
                val_loss=val_loss,
                state_dict={key: value.detach().cpu().clone() for key, value in model.state_dict().items()},
            )
            torch.save(
                {
                    "epoch": epoch,
                    "val_acc": val_acc,
                    "val_loss": val_loss,
                    "state_dict": best.state_dict,
                },
                best_checkpoint_path,
            )
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1

        history_rows.append(
            {
                "run_id": config["artifacts"]["experiment_name"],
                "config_name": Path(config["_config_path"]).name,
                "seed": int(config["seed"]),
                "epoch": epoch,
                "train_loss": train_loss,
                "train_acc": train_acc,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "lr": optimizer.param_groups[0]["lr"],
                "is_best": is_best,
            }
        )
        epoch_progress.set_postfix(
            train_loss=f"{train_loss:.4f}",
            train_acc=f"{train_acc:.4f}",
            val_loss=f"{val_loss:.4f}",
            val_acc=f"{val_acc:.4f}",
            best_epoch=best.epoch if best is not None else epoch,
        )

        if epochs_without_improvement >= int(training_cfg["early_stopping_patience"]):
            break

    assert best is not None

    history = pd.DataFrame(history_rows)
    summary = {
        "device_used": str(device),
        "best_epoch": best.epoch,
        "best_val_acc": best.val_acc,
        "best_val_loss": best.val_loss,
        "num_train_samples": int(train_idx.shape[0]),
        "num_val_samples": int(val_idx.shape[0]),
        "class_names": labeled.class_names,
        "normalization_mean": mean.tolist(),
        "normalization_std": std.tolist(),
    }
    return history, summary, best, mean, std


def retrain_full_and_export(
    config: dict[str, Any],
    final_artifact_dir: Path,
    best_epoch: int,
) -> None:
    labeled = load_labeled_data(resolve_path(config, config["data"]["labeled_npz"]))
    hidden = load_hidden_data(resolve_path(config, config["data"]["hidden_npz"]))

    mean, std = compute_channel_stats(labeled.images)
    train_transform, eval_transform = build_transforms(mean, std, config["augmentation"])

    full_dataset = NPImageDataset(
        images=labeled.images,
        labels=labeled.labels,
        sample_ids=labeled.sample_ids,
        transform=train_transform,
    )
    hidden_dataset = NPImageDataset(
        images=hidden.images,
        labels=None,
        sample_ids=hidden.sample_ids,
        transform=eval_transform,
    )

    training_cfg = config["training"]
    batch_size = int(training_cfg["batch_size"])
    num_workers = int(training_cfg["num_workers"])
    full_loader = make_loader(full_dataset, batch_size=batch_size, shuffle=True, num_workers=num_workers)
    hidden_loader = make_loader(hidden_dataset, batch_size=batch_size, shuffle=False, num_workers=num_workers)

    device = get_device(config["device"]["preference"])
    model = build_model(config, num_classes=len(labeled.class_names)).to(device)
    class_weights = None
    if bool(training_cfg["use_class_weights"]):
        class_weights = compute_class_weights(labeled.labels, len(labeled.class_names)).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = AdamW(model.parameters(), lr=float(training_cfg["lr"]), weight_decay=float(training_cfg["weight_decay"]))

    full_progress = tqdm(
        range(1, best_epoch + 1),
        desc="full-data retrain",
        dynamic_ncols=True,
    )
    for epoch in full_progress:
        train_loss, train_acc = run_epoch(
            model,
            full_loader,
            criterion,
            device,
            optimizer,
            epoch=epoch,
            total_epochs=best_epoch,
            stage_name="full-train",
        )
        full_progress.set_postfix(train_loss=f"{train_loss:.4f}", train_acc=f"{train_acc:.4f}")

    final_artifact_dir.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "state_dict": model.state_dict(),
            "class_names": labeled.class_names,
            "best_epoch": best_epoch,
        },
        final_artifact_dir / "checkpoint.pt",
    )
    save_json(
        {
            "stem_channels": int(config["model"]["stem_channels"]),
            "stage_channels": [int(value) for value in config["model"]["stage_channels"]],
            "blocks_per_stage": [int(value) for value in config["model"]["blocks_per_stage"]],
            "dropout": config["model"]["dropout"],
            "best_epoch": best_epoch,
            "device_preference": config["device"]["preference"],
            "batch_size": int(training_cfg["batch_size"]),
            "lr": float(training_cfg["lr"]),
            "weight_decay": float(training_cfg["weight_decay"]),
            "use_class_weights": bool(training_cfg["use_class_weights"]),
        },
        final_artifact_dir / "config.json",
    )
    save_json(
        {
            "mean": mean.tolist(),
            "std": std.tolist(),
            "class_names": labeled.class_names,
        },
        final_artifact_dir / "preprocess.json",
    )
    save_json(
        {
            "trained_on_full_labeled_pool": True,
            "num_labeled_samples": int(labeled.images.shape[0]),
            "num_hidden_samples": int(hidden.images.shape[0]),
            "best_epoch": best_epoch,
            "device_used": str(device),
        },
        final_artifact_dir / "summary.json",
    )

    sample_ids, predicted_labels = predict_labels(model, hidden_loader, device)
    export_predictions(sample_ids, predicted_labels, final_artifact_dir.parent / "predictions.csv")


def run_training_from_config(config_path: str | Path) -> dict[str, Any]:
    config = load_config(config_path)
    set_seed(int(config["seed"]))

    run_output_dir = resolve_path(config, config["artifacts"]["run_output_dir"])
    final_artifact_root = resolve_path(config, config["artifacts"]["final_artifact_dir"])
    experiment_name = str(config["artifacts"]["experiment_name"])
    run_dir = run_output_dir / experiment_name
    run_dir.mkdir(parents=True, exist_ok=True)
    selected_device = get_device(config["device"]["preference"])
    print(f"[q3] running on device: {selected_device}")

    history, summary, best, _mean, _std = train_validation_run(config, run_dir)

    train_log_path = final_artifact_root / "train_log.csv"
    curve_path = final_artifact_root / "training_curve.png"
    model_artifact_dir = final_artifact_root / "model_artifact"

    save_train_log(history.to_dict(orient="records"), train_log_path)
    plot_training_curve(history, curve_path)
    retrain_full_and_export(config, model_artifact_dir, best_epoch=best.epoch)

    shutil.copy2(config["_config_path"], run_dir / Path(config["_config_path"]).name)
    save_json(summary, run_dir / "validation_summary.json")

    return {
        "run_dir": str(run_dir),
        "train_log": str(train_log_path),
        "curve": str(curve_path),
        "model_artifact": str(model_artifact_dir),
        "predictions": str(final_artifact_root / "predictions.csv"),
        "best_epoch": best.epoch,
        "best_val_acc": best.val_acc,
        "best_val_loss": best.val_loss,
    }
