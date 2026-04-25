"""NCN-style GNN link prediction pipeline for HW2 Part 2."""

from __future__ import annotations

import argparse
import copy
import random
import time
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import prepare


@dataclass(frozen=True)
class PipelineResult:
    val_accuracy: float
    threshold: float
    predictions: np.ndarray
    output_path: Path


def select_device(device_name: str | None = None) -> torch.device:
    if device_name:
        return torch.device(device_name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _normalized_sparse_adjacency(graph: prepare.PositiveGraph, device: torch.device) -> torch.Tensor:
    edges = graph.edges
    rows = []
    cols = []
    if len(edges):
        rows.extend(edges[:, 0].tolist())
        cols.extend(edges[:, 1].tolist())
        rows.extend(edges[:, 1].tolist())
        cols.extend(edges[:, 0].tolist())
    rows.extend(range(graph.num_nodes))
    cols.extend(range(graph.num_nodes))

    row = torch.tensor(rows, dtype=torch.long, device=device)
    col = torch.tensor(cols, dtype=torch.long, device=device)
    deg = torch.zeros(graph.num_nodes, dtype=torch.float32, device=device)
    deg.scatter_add_(0, row, torch.ones_like(row, dtype=torch.float32))
    vals = deg[row].clamp_min(1).rsqrt() * deg[col].clamp_min(1).rsqrt()
    idx = torch.stack([row, col], dim=0)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Sparse invariant checks are implicitly disabled.*")
        return torch.sparse_coo_tensor(
            idx,
            vals,
            (graph.num_nodes, graph.num_nodes),
            device=device,
            check_invariants=True,
        ).coalesce()


def common_neighbor_mean(z: torch.Tensor, pairs: torch.Tensor, graph: prepare.PositiveGraph) -> torch.Tensor:
    rows = []
    zero = z.new_zeros(z.size(1))
    for u_raw, v_raw in pairs.detach().cpu().tolist():
        u, v = int(u_raw), int(v_raw)
        common = graph.neighbors[u] & graph.neighbors[v]
        if not common:
            rows.append(zero)
        else:
            idx = torch.tensor(sorted(common), dtype=torch.long, device=z.device)
            rows.append(z.index_select(0, idx).mean(dim=0))
    return torch.stack(rows, dim=0)


class NCNLinkPredictor(nn.Module):
    def __init__(
        self,
        num_nodes: int,
        embedding_dim: int = 64,
        hidden_dim: int = 128,
        structural_dim: int = prepare.STRUCTURAL_FEATURE_DIM,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.embedding = nn.Embedding(num_nodes, embedding_dim)
        self.gcn1 = nn.Linear(embedding_dim, hidden_dim)
        self.gcn2 = nn.Linear(hidden_dim, embedding_dim)
        self.dropout = nn.Dropout(dropout)
        pair_dim = embedding_dim * 5 + structural_dim
        self.decoder = nn.Sequential(
            nn.Linear(pair_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )
        self._adj_cache: dict[tuple[int, str, int], torch.Tensor] = {}
        self.reset_parameters()

    def reset_parameters(self) -> None:
        nn.init.normal_(self.embedding.weight, mean=0.0, std=0.1)
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def encode(self, graph: prepare.PositiveGraph, device: torch.device) -> torch.Tensor:
        key = (id(graph), str(device), len(graph.edges))
        adj = self._adj_cache.get(key)
        if adj is None:
            adj = _normalized_sparse_adjacency(graph, device)
            self._adj_cache[key] = adj
        x = self.embedding.weight
        h = torch.sparse.mm(adj, x)
        h = F.relu(self.gcn1(h))
        h = self.dropout(h)
        h = torch.sparse.mm(adj, h)
        h = self.gcn2(h)
        return h

    def forward(
        self,
        pairs: torch.Tensor,
        graph: prepare.PositiveGraph,
        structural: torch.Tensor,
    ) -> torch.Tensor:
        device = pairs.device
        z = self.encode(graph, device)
        u = pairs[:, 0]
        v = pairs[:, 1]
        zu = z.index_select(0, u)
        zv = z.index_select(0, v)
        cn = common_neighbor_mean(z, pairs, graph)
        rep = torch.cat([zu, zv, zu * zv, torch.abs(zu - zv), cn, structural], dim=1)
        return self.decoder(rep).squeeze(-1)


def train_one_epoch(
    model: NCNLinkPredictor,
    optimizer: torch.optim.Optimizer,
    pairs: torch.Tensor,
    labels: torch.Tensor,
    structural: torch.Tensor,
    graph: prepare.PositiveGraph,
    batch_size: int,
    device: torch.device,
) -> float:
    model.train()
    order = torch.randperm(len(pairs), device=device)
    total_loss = 0.0
    total_count = 0
    for start in range(0, len(order), batch_size):
        idx = order[start : start + batch_size]
        batch_pairs = pairs.index_select(0, idx)
        batch_labels = labels.index_select(0, idx)
        batch_structural = structural.index_select(0, idx)
        optimizer.zero_grad(set_to_none=True)
        logits = model(batch_pairs, graph, batch_structural)
        loss = F.binary_cross_entropy_with_logits(logits, batch_labels)
        loss.backward()
        optimizer.step()
        count = len(idx)
        total_loss += float(loss.detach().cpu()) * count
        total_count += count
    return total_loss / max(total_count, 1)


@torch.no_grad()
def predict_proba(
    model: NCNLinkPredictor,
    pairs: torch.Tensor,
    structural: torch.Tensor,
    graph: prepare.PositiveGraph,
    batch_size: int,
    device: torch.device,
) -> np.ndarray:
    model.eval()
    probs = []
    for start in range(0, len(pairs), batch_size):
        batch_pairs = pairs[start : start + batch_size]
        batch_structural = structural[start : start + batch_size]
        logits = model(batch_pairs, graph, batch_structural)
        probs.append(torch.sigmoid(logits).detach().cpu().numpy())
    return np.concatenate(probs) if probs else np.empty(0, dtype=np.float32)


def choose_threshold(probs: np.ndarray, labels: np.ndarray) -> tuple[float, float]:
    best_threshold = 0.5
    best_acc = -1.0
    for threshold in np.linspace(0.30, 0.70, 41):
        pred = (probs >= threshold).astype(np.int64)
        acc = float((pred == labels).mean())
        if acc > best_acc:
            best_acc = acc
            best_threshold = float(threshold)
    return best_threshold, best_acc


def _to_tensor(array: np.ndarray, dtype: torch.dtype, device: torch.device) -> torch.Tensor:
    return torch.tensor(array, dtype=dtype, device=device)


def _standardize_features(
    train_features: np.ndarray,
    *other_features: np.ndarray,
) -> tuple[np.ndarray, ...]:
    mean = train_features.mean(axis=0, keepdims=True)
    std = train_features.std(axis=0, keepdims=True)
    std[std < 1e-6] = 1.0
    return tuple(((features - mean) / std).astype(np.float32) for features in (train_features, *other_features))


def _fit_model(
    graph: prepare.PositiveGraph,
    pairs_np: np.ndarray,
    labels_np: np.ndarray,
    structural_np: np.ndarray,
    num_nodes: int,
    seed: int,
    embedding_dim: int,
    hidden_dim: int,
    epochs: int,
    batch_size: int,
    lr: float,
    weight_decay: float,
    device: torch.device,
) -> NCNLinkPredictor:
    set_seed(seed)
    model = NCNLinkPredictor(
        num_nodes=num_nodes,
        embedding_dim=embedding_dim,
        hidden_dim=hidden_dim,
        structural_dim=prepare.STRUCTURAL_FEATURE_DIM,
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    pairs = _to_tensor(pairs_np, torch.long, device)
    labels = _to_tensor(labels_np.astype(np.float32), torch.float32, device)
    structural = _to_tensor(structural_np, torch.float32, device)
    for _ in range(epochs):
        train_one_epoch(model, optimizer, pairs, labels, structural, graph, batch_size, device)
    return model


def run_pipeline(
    data: prepare.PPIData | None = None,
    output_path: str | Path = "predictions.csv",
    seed: int = 42,
    val_frac: float = 0.2,
    embedding_dim: int = 64,
    hidden_dim: int = 128,
    epochs: int = 60,
    final_epochs: int = 80,
    batch_size: int = 4096,
    patience: int = 10,
    lr: float = 1e-3,
    weight_decay: float = 1e-4,
    device_name: str | None = None,
) -> PipelineResult:
    t0 = time.time()
    set_seed(seed)
    data = data or prepare.load_ppi_data("data")
    device = select_device(device_name)

    pairs, labels, label_lookup = prepare.deduplicate_labeled_pairs(data.query_pairs, data.query_labels)
    split = prepare.make_train_val_split(pairs, labels, val_frac=val_frac, seed=seed)
    train_graph = prepare.build_positive_graph(pairs, labels, split.train_idx, data.num_nodes)

    train_pairs = pairs[split.train_idx]
    train_labels = labels[split.train_idx]
    val_pairs = pairs[split.val_idx]
    val_labels = labels[split.val_idx]
    train_features = prepare.compute_structural_features(train_pairs, train_graph)
    val_features = prepare.compute_structural_features(val_pairs, train_graph)
    train_features, val_features = _standardize_features(train_features, val_features)

    model = NCNLinkPredictor(
        num_nodes=data.num_nodes,
        embedding_dim=embedding_dim,
        hidden_dim=hidden_dim,
        structural_dim=prepare.STRUCTURAL_FEATURE_DIM,
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    train_pairs_t = _to_tensor(train_pairs, torch.long, device)
    train_labels_t = _to_tensor(train_labels.astype(np.float32), torch.float32, device)
    train_features_t = _to_tensor(train_features, torch.float32, device)
    val_pairs_t = _to_tensor(val_pairs, torch.long, device)
    val_features_t = _to_tensor(val_features, torch.float32, device)

    best_state = copy.deepcopy(model.state_dict())
    threshold = 0.5
    val_acc = -1.0
    stale_epochs = 0
    for _ in range(max(epochs, 1)):
        train_one_epoch(
            model=model,
            optimizer=optimizer,
            pairs=train_pairs_t,
            labels=train_labels_t,
            structural=train_features_t,
            graph=train_graph,
            batch_size=batch_size,
            device=device,
        )
        val_probs = predict_proba(model, val_pairs_t, val_features_t, train_graph, batch_size, device)
        epoch_threshold, epoch_acc = choose_threshold(val_probs, val_labels)
        if epoch_acc > val_acc:
            val_acc = epoch_acc
            threshold = epoch_threshold
            best_state = copy.deepcopy(model.state_dict())
            stale_epochs = 0
        else:
            stale_epochs += 1
            if stale_epochs >= patience:
                break

    model.load_state_dict(best_state)

    final_idx = np.arange(len(pairs), dtype=np.int64)
    final_graph = prepare.build_positive_graph(pairs, labels, final_idx, data.num_nodes)
    final_features = prepare.compute_structural_features(pairs, final_graph)
    hidden_pairs = prepare.canonicalize_pairs(data.hidden_query_pairs)
    hidden_features = prepare.compute_structural_features(hidden_pairs, final_graph)
    final_features, hidden_features = _standardize_features(final_features, hidden_features)

    final_model = _fit_model(
        graph=final_graph,
        pairs_np=pairs,
        labels_np=labels,
        structural_np=final_features,
        num_nodes=data.num_nodes,
        seed=seed + 1,
        embedding_dim=embedding_dim,
        hidden_dim=hidden_dim,
        epochs=final_epochs,
        batch_size=batch_size,
        lr=lr,
        weight_decay=weight_decay,
        device=device,
    )

    hidden_probs = predict_proba(
        final_model,
        _to_tensor(hidden_pairs, torch.long, device),
        _to_tensor(hidden_features, torch.float32, device),
        final_graph,
        batch_size,
        device,
    )
    predictions = (hidden_probs >= threshold).astype(np.int64)
    for i, pair in enumerate(hidden_pairs):
        key = (int(pair[0]), int(pair[1]))
        if key in label_lookup:
            predictions[i] = label_lookup[key]

    output_path = Path(output_path)
    prepare.write_predictions_csv(output_path, data.hidden_query_ids, predictions)
    prepare.validate_predictions_csv(output_path, data.hidden_query_ids)

    elapsed = time.time() - t0
    print("---")
    print(f"val_acc:          {val_acc:.6f}")
    print(f"threshold:        {threshold:.2f}")
    print(f"num_predictions:  {len(predictions)}")
    print(f"output_path:      {output_path}")
    print(f"elapsed_seconds:  {elapsed:.1f}")
    return PipelineResult(
        val_accuracy=val_acc,
        threshold=threshold,
        predictions=predictions,
        output_path=output_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Train NCN-style PPI link predictor and export predictions.csv")
    parser.add_argument("--output", default="predictions.csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--final-epochs", type=int, default=80)
    parser.add_argument("--embedding-dim", type=int, default=64)
    parser.add_argument("--hidden-dim", type=int, default=128)
    parser.add_argument("--batch-size", type=int, default=4096)
    parser.add_argument("--device", default=None)
    args = parser.parse_args()
    run_pipeline(
        output_path=args.output,
        seed=args.seed,
        epochs=args.epochs,
        final_epochs=args.final_epochs,
        embedding_dim=args.embedding_dim,
        hidden_dim=args.hidden_dim,
        batch_size=args.batch_size,
        device_name=args.device,
    )


if __name__ == "__main__":
    main()
