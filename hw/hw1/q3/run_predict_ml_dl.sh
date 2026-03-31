#!/bin/zsh
set -euo pipefail

ENV_PYTHON="/opt/homebrew/Caskroom/miniconda/base/envs/ml-dl/bin/python"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

exec "$ENV_PYTHON" "$SCRIPT_DIR/predict.py" "$@"
