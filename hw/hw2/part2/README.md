# HW2 Part 2: NCN-Style PPI Link Prediction

This project adapts the small `autoresearch` template for the CS177 HW2 Part 2
GNN task. The goal is to train a graph-structure-aware model for protein-protein
interaction link prediction and export a valid `predictions.csv`.

## Files

- `prepare.py` - fixed homework data utilities, graph construction, structural
  features, and `predictions.csv` validation.
- `train.py` - NCN-style GNN model, training loop, threshold selection, final
  retraining, and hidden-test export.
- `hw2_part2_gnn.ipynb` - released assignment notebook retained with the runnable
  project files.
- `data/ppi_labeled.npz` - labeled query pairs.
- `data/ppi_hidden_test.npz` - hidden-test query pairs.
- `tests/` - unittest suite covering data utilities, model behavior, and a tiny
  end-to-end pipeline.

## Run Tests

```bash
uv run python -m unittest discover -s tests -v
```

## Train and Export

```bash
uv run python train.py
```

This writes `predictions.csv` in the project root. The file is validated before
the script exits.

For a quick smoke run:

```bash
uv run python train.py --epochs 1 --final-epochs 1 --batch-size 8192
```

## Method

The model uses only released graph information:

- the message-passing graph is built from positive training edges;
- negative pairs remain supervised examples, never graph edges;
- validation experiments exclude validation pairs from the graph;
- the final export graph is built from all visible positive labeled edges.

The link predictor combines a lightweight GCN encoder with an NCN-style decoder
using endpoint embeddings, elementwise products, absolute differences, common
neighbor embedding averages, and structural overlap features.

No PyG or DGL dependency is required. Runtime dependencies are intentionally
minimal: NumPy and PyTorch.
