# Autoresearch Program: HW2 PPI Link Prediction

This repo is now configured for CS177 HW2 Part 2.

## Goal

Improve validation accuracy for PPI link prediction and produce a valid
`predictions.csv` for the hidden-test query IDs.

## Conventions

- Treat `prepare.py` as fixed data/evaluation infrastructure.
- Iterate primarily in `train.py`.
- Keep dependencies minimal and runnable with `uv`.
- Keep the model explicitly graph-based: message passing must use positive
  training edges, and the decoder should preserve common-neighbor/NCN-style
  structure.
- Never add validation, hidden-test, or negative pairs as graph edges during
  validation experiments.

## Commands

Run tests:

```bash
uv run python -m unittest discover -s tests -v
```

Run training/export:

```bash
uv run python train.py
```

Quick smoke run:

```bash
uv run python train.py --epochs 1 --final-epochs 1 --batch-size 8192
```

## Result Logging

Use `results.tsv` for experiment notes. Suggested columns:

```text
run_id	val_acc	threshold	status	description
```

`results.tsv`, logs, checkpoints, and generated zip files should remain
untracked unless the user explicitly asks otherwise.
