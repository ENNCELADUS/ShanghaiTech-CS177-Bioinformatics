from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Iterable

_CACHE_ROOT = Path(tempfile.gettempdir()) / "q3-artifact-cache"
_CACHE_ROOT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_CACHE_ROOT / "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(_CACHE_ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def ensure_matplotlib_cache() -> None:
    cache_dir = _CACHE_ROOT / "matplotlib"
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(cache_dir))


def save_train_log(rows: Iterable[dict], path: str | Path) -> pd.DataFrame:
    dataframe = pd.DataFrame(list(rows))
    dataframe.to_csv(path, index=False)
    return dataframe


def plot_training_curve(history: pd.DataFrame, path: str | Path) -> None:
    ensure_matplotlib_cache()
    figure, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].plot(history["epoch"], history["train_loss"], label="train loss")
    axes[0].plot(history["epoch"], history["val_loss"], label="val loss")
    axes[0].set_title("Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()

    axes[1].plot(history["epoch"], history["train_acc"], label="train acc")
    axes[1].plot(history["epoch"], history["val_acc"], label="val acc")
    axes[1].set_title("Accuracy")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()

    figure.tight_layout()
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)


def save_json(payload: dict, path: str | Path) -> None:
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)


def export_predictions(sample_ids: list[int] | pd.Series, labels: list[int] | pd.Series, path: str | Path) -> pd.DataFrame:
    frame = pd.DataFrame({"sample_id": sample_ids, "label": labels})
    frame.to_csv(path, index=False)
    return frame
