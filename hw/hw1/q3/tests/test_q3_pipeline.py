from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from q3_pipeline.artifacts import export_predictions
from q3_pipeline.data import compute_channel_stats, make_stratified_split
from q3_pipeline.model import SmallResNet
from q3_pipeline.trainer import get_device


def test_make_stratified_split_preserves_all_classes() -> None:
    labels = np.array([0] * 20 + [1] * 30 + [2] * 25 + [3] * 15)
    train_idx, val_idx = make_stratified_split(labels, val_ratio=0.2, seed=177)

    assert train_idx.size + val_idx.size == labels.size
    assert set(labels[train_idx]) == {0, 1, 2, 3}
    assert set(labels[val_idx]) == {0, 1, 2, 3}


def test_compute_channel_stats_shapes_and_positive_std() -> None:
    images = np.random.randint(0, 256, size=(16, 28, 28, 3), dtype=np.uint8)
    mean, std = compute_channel_stats(images)

    assert mean.shape == (3,)
    assert std.shape == (3,)
    assert np.all(std > 0)


def test_small_resnet_forward_shape() -> None:
    model = SmallResNet(
        stem_channels=32,
        stage_channels=[32, 64, 128, 256],
        blocks_per_stage=[2, 2, 2, 2],
        dropout=0.35,
        num_classes=8,
    )
    batch = torch.randn(4, 3, 28, 28)
    output = model(batch)
    assert output.shape == (4, 8)


def test_export_predictions_format(tmp_path: Path) -> None:
    output_path = tmp_path / "predictions.csv"
    export_predictions([10, 20, 30], [1, 2, 3], output_path)

    frame = pd.read_csv(output_path)
    assert list(frame.columns) == ["sample_id", "label"]
    assert frame.to_dict(orient="list") == {"sample_id": [10, 20, 30], "label": [1, 2, 3]}


def test_get_device_prefers_cpu_when_mps_unavailable() -> None:
    device = get_device("mps")
    if torch.backends.mps.is_available():
        assert str(device) == "mps"
    else:
        assert str(device) == "cpu"
