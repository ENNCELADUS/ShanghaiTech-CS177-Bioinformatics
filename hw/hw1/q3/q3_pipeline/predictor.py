from __future__ import annotations

import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader
from torchvision import transforms

from .data import NPImageDataset, load_hidden_data
from .model import SmallResNet
from .trainer import collate_batch, get_device, predict_labels


def load_json(path: str | Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def run_prediction(model_artifact_dir: str | Path, hidden_npz_path: str | Path, output_csv: str | Path) -> str:
    artifact_dir = Path(model_artifact_dir)
    checkpoint = torch.load(artifact_dir / "checkpoint.pt", map_location="cpu")
    preprocess = load_json(artifact_dir / "preprocess.json")
    model_config = load_json(artifact_dir / "config.json")

    hidden = load_hidden_data(hidden_npz_path)
    transform = transforms.Compose(
        [
            transforms.ToTensor(),
            transforms.Normalize(mean=preprocess["mean"], std=preprocess["std"]),
        ]
    )
    dataset = NPImageDataset(hidden.images, None, hidden.sample_ids, transform)
    loader = DataLoader(dataset, batch_size=128, shuffle=False, num_workers=0, collate_fn=collate_batch)

    model = SmallResNet(
        stem_channels=int(model_config["stem_channels"]),
        stage_channels=[int(value) for value in model_config["stage_channels"]],
        blocks_per_stage=[int(value) for value in model_config["blocks_per_stage"]],
        dropout=float(model_config["dropout"]),
        num_classes=len(preprocess["class_names"]),
    )
    model.load_state_dict(checkpoint["state_dict"])

    device = get_device(str(model_config.get("device_preference", "mps")))
    model = model.to(device)
    sample_ids, predicted_labels = predict_labels(model, loader, device)

    import pandas as pd

    frame = pd.DataFrame({"sample_id": sample_ids, "label": predicted_labels})
    frame.to_csv(output_csv, index=False)
    return str(output_csv)
