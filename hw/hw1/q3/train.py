from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from q3_pipeline.trainer import run_training_from_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the Question 3 CNN pipeline.")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent / "configs" / "q3_cnn.yaml"),
        help="Path to the YAML config file.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_training_from_config(args.config)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
