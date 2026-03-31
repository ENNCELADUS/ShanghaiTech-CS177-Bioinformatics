from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from q3_pipeline.predictor import run_prediction


def parse_args() -> argparse.Namespace:
    project_dir = Path(__file__).resolve().parent
    hw1_dir = project_dir.parent
    parser = argparse.ArgumentParser(description="Export hidden-test predictions from a saved Question 3 artifact.")
    parser.add_argument(
        "--model-artifact",
        default=str(hw1_dir / "model_artifact"),
        help="Path to model_artifact directory.",
    )
    parser.add_argument(
        "--hidden-npz",
        default=str(hw1_dir / "data" / "hw1_q3_hidden_test.npz"),
        help="Path to hidden-test NPZ.",
    )
    parser.add_argument(
        "--output",
        default=str(hw1_dir / "predictions.csv"),
        help="Path to predictions CSV.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    path = run_prediction(args.model_artifact, args.hidden_npz, args.output)
    print(path)


if __name__ == "__main__":
    main()
