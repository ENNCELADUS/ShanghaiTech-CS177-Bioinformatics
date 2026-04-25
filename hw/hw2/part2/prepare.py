"""Fixed PPI data and evaluation utilities for HW2 Part 2.

This file owns the data contract, graph construction, structural features, and
submission validation. Model experiments should live in train.py.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np


STRUCTURAL_FEATURE_DIM = 7


@dataclass(frozen=True)
class PPIData:
    query_pairs: np.ndarray
    query_labels: np.ndarray
    query_ids: np.ndarray
    hidden_query_pairs: np.ndarray
    hidden_query_ids: np.ndarray
    num_nodes: int
    label_names: np.ndarray


@dataclass(frozen=True)
class Split:
    train_idx: np.ndarray
    val_idx: np.ndarray


@dataclass(frozen=True)
class PositiveGraph:
    num_nodes: int
    edges: np.ndarray
    neighbors: list[set[int]]
    degrees: np.ndarray


def load_ppi_data(data_dir: str | Path = "data") -> PPIData:
    data_dir = Path(data_dir)
    labeled = np.load(data_dir / "ppi_labeled.npz", allow_pickle=False)
    hidden = np.load(data_dir / "ppi_hidden_test.npz", allow_pickle=False)
    return PPIData(
        query_pairs=labeled["query_pairs"].astype(np.int64),
        query_labels=labeled["query_labels"].astype(np.int64),
        query_ids=labeled["query_ids"].astype(np.int64),
        hidden_query_pairs=hidden["query_pairs"].astype(np.int64),
        hidden_query_ids=hidden["query_ids"].astype(np.int64),
        num_nodes=int(labeled["num_nodes"]),
        label_names=labeled["label_names"],
    )


def canonicalize_pairs(pairs: np.ndarray) -> np.ndarray:
    pairs = np.asarray(pairs, dtype=np.int64)
    if pairs.ndim != 2 or pairs.shape[1] != 2:
        raise ValueError(f"pairs must have shape (n, 2), got {pairs.shape}")
    left = np.minimum(pairs[:, 0], pairs[:, 1])
    right = np.maximum(pairs[:, 0], pairs[:, 1])
    return np.stack([left, right], axis=1)


def deduplicate_labeled_pairs(
    pairs: np.ndarray,
    labels: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, dict[tuple[int, int], int]]:
    pairs = canonicalize_pairs(pairs)
    labels = np.asarray(labels, dtype=np.int64)
    if len(pairs) != len(labels):
        raise ValueError("pairs and labels must have the same length")

    grouped: dict[tuple[int, int], list[int]] = defaultdict(list)
    for pair, label in zip(pairs, labels):
        if int(label) not in (0, 1):
            raise ValueError(f"labels must be binary, got {label}")
        grouped[(int(pair[0]), int(pair[1]))].append(int(label))

    unique_pairs = []
    unique_labels = []
    label_lookup = {}
    for pair in sorted(grouped):
        counts = Counter(grouped[pair])
        # Deterministic tie-break toward 1. Ties are rare conflicting duplicates.
        label = 1 if counts[1] >= counts[0] else 0
        unique_pairs.append(pair)
        unique_labels.append(label)
        label_lookup[pair] = label

    return (
        np.asarray(unique_pairs, dtype=np.int64),
        np.asarray(unique_labels, dtype=np.int64),
        label_lookup,
    )


def make_train_val_split(
    pairs: np.ndarray,
    labels: np.ndarray,
    val_frac: float = 0.2,
    seed: int = 42,
) -> Split:
    del pairs  # split uses labels only, keeping the signature explicit.
    labels = np.asarray(labels, dtype=np.int64)
    if not 0.0 < val_frac < 1.0:
        raise ValueError("val_frac must be between 0 and 1")

    rng = np.random.default_rng(seed)
    val_parts = []
    train_parts = []
    for label in (0, 1):
        idx = np.flatnonzero(labels == label)
        shuffled = idx.copy()
        rng.shuffle(shuffled)
        n_val = max(1, int(round(len(shuffled) * val_frac)))
        n_val = min(n_val, len(shuffled) - 1) if len(shuffled) > 1 else len(shuffled)
        val_parts.append(np.sort(shuffled[:n_val]))
        train_parts.append(np.sort(shuffled[n_val:]))

    train_idx = np.concatenate(train_parts)
    val_idx = np.concatenate(val_parts)
    rng.shuffle(train_idx)
    rng.shuffle(val_idx)
    return Split(train_idx=train_idx.astype(np.int64), val_idx=val_idx.astype(np.int64))


def build_positive_graph(
    pairs: np.ndarray,
    labels: np.ndarray,
    train_idx: np.ndarray,
    num_nodes: int,
) -> PositiveGraph:
    pairs = canonicalize_pairs(pairs)
    labels = np.asarray(labels, dtype=np.int64)
    train_idx = np.asarray(train_idx, dtype=np.int64)
    neighbors = [set() for _ in range(num_nodes)]
    edge_set: set[tuple[int, int]] = set()

    for idx in train_idx:
        if int(labels[idx]) != 1:
            continue
        u, v = map(int, pairs[idx])
        if u == v:
            continue
        if not (0 <= u < num_nodes and 0 <= v < num_nodes):
            raise ValueError(f"node id out of range in edge {(u, v)}")
        edge = (min(u, v), max(u, v))
        if edge in edge_set:
            continue
        edge_set.add(edge)
        neighbors[u].add(v)
        neighbors[v].add(u)

    edges = np.asarray(sorted(edge_set), dtype=np.int64)
    if edges.size == 0:
        edges = np.empty((0, 2), dtype=np.int64)
    degrees = np.asarray([len(n) for n in neighbors], dtype=np.float32)
    return PositiveGraph(num_nodes=num_nodes, edges=edges, neighbors=neighbors, degrees=degrees)


def compute_structural_features(pairs: np.ndarray, graph: PositiveGraph) -> np.ndarray:
    pairs = canonicalize_pairs(pairs)
    out = np.zeros((len(pairs), STRUCTURAL_FEATURE_DIM), dtype=np.float32)
    for i, (u_raw, v_raw) in enumerate(pairs):
        u, v = int(u_raw), int(v_raw)
        nu = graph.neighbors[u] if 0 <= u < graph.num_nodes else set()
        nv = graph.neighbors[v] if 0 <= v < graph.num_nodes else set()
        common = nu & nv
        union = nu | nv
        cn = float(len(common))
        jaccard = cn / len(union) if union else 0.0
        aa = sum(1.0 / np.log(graph.degrees[w]) for w in common if graph.degrees[w] > 1.0)
        ra = sum(1.0 / graph.degrees[w] for w in common if graph.degrees[w] > 0.0)
        du = float(graph.degrees[u]) if 0 <= u < graph.num_nodes else 0.0
        dv = float(graph.degrees[v]) if 0 <= v < graph.num_nodes else 0.0
        out[i] = np.asarray([cn, jaccard, aa, ra, du, dv, du * dv], dtype=np.float32)
    return out


def write_predictions_csv(path: str | Path, query_ids: np.ndarray, labels: np.ndarray) -> None:
    query_ids = np.asarray(query_ids, dtype=np.int64)
    labels = np.asarray(labels, dtype=np.int64)
    if len(query_ids) != len(labels):
        raise ValueError("query_ids and labels must have the same length")
    path = Path(path)
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["query_id", "label"])
        for query_id, label in zip(query_ids, labels):
            writer.writerow([int(query_id), int(label)])


def validate_predictions_csv(path: str | Path, expected_query_ids: np.ndarray) -> None:
    expected_query_ids = np.asarray(expected_query_ids, dtype=np.int64)
    path = Path(path)
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["query_id", "label"]:
            raise ValueError(f"expected columns query_id,label, got {reader.fieldnames}")
        rows = list(reader)

    if len(rows) != len(expected_query_ids):
        raise ValueError(f"expected {len(expected_query_ids)} rows, got {len(rows)}")

    seen_ids = []
    for row in rows:
        try:
            query_id = int(row["query_id"])
            label = int(row["label"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid prediction row {row}") from exc
        if label not in (0, 1):
            raise ValueError(f"label must be 0 or 1, got {label}")
        seen_ids.append(query_id)

    if seen_ids != expected_query_ids.astype(int).tolist():
        raise ValueError("query_id values do not match hidden-test IDs in order")
