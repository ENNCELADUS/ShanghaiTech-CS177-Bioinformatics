import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tests._legacy_stubs import install_prepare_import_stubs

install_prepare_import_stubs()
import prepare


class PrepareUtilitiesTest(unittest.TestCase):
    def test_load_ppi_data_reads_homework_files(self):
        data = prepare.load_ppi_data("data")

        self.assertEqual(data.num_nodes, 14978)
        self.assertEqual(data.query_pairs.shape, (103351, 2))
        self.assertEqual(data.query_labels.shape, (103351,))
        self.assertEqual(data.hidden_query_pairs.shape, (25838, 2))
        self.assertEqual(data.hidden_query_ids.shape, (25838,))

    def test_canonicalize_pairs_sorts_undirected_endpoints(self):
        pairs = np.array([[5, 2], [1, 4], [3, 3]], dtype=np.int64)

        out = prepare.canonicalize_pairs(pairs)

        np.testing.assert_array_equal(out, np.array([[2, 5], [1, 4], [3, 3]]))
        self.assertFalse(np.shares_memory(pairs, out))

    def test_deduplicate_labeled_pairs_uses_majority_vote(self):
        pairs = np.array([[2, 1], [1, 2], [4, 5], [5, 4], [7, 8]], dtype=np.int64)
        labels = np.array([1, 1, 0, 1, 0], dtype=np.int64)

        unique_pairs, unique_labels, label_lookup = prepare.deduplicate_labeled_pairs(pairs, labels)

        self.assertEqual(unique_pairs.tolist(), [[1, 2], [4, 5], [7, 8]])
        self.assertEqual(unique_labels.tolist(), [1, 1, 0])
        self.assertEqual(label_lookup[(1, 2)], 1)
        self.assertEqual(label_lookup[(4, 5)], 1)
        self.assertEqual(label_lookup[(7, 8)], 0)

    def test_train_val_split_is_deterministic_and_stratified(self):
        pairs = np.array([[i, i + 1] for i in range(20)], dtype=np.int64)
        labels = np.array([0, 1] * 10, dtype=np.int64)

        split_a = prepare.make_train_val_split(pairs, labels, val_frac=0.25, seed=123)
        split_b = prepare.make_train_val_split(pairs, labels, val_frac=0.25, seed=123)

        np.testing.assert_array_equal(split_a.train_idx, split_b.train_idx)
        np.testing.assert_array_equal(split_a.val_idx, split_b.val_idx)
        self.assertEqual(len(split_a.val_idx), 4)
        self.assertEqual(labels[split_a.val_idx].sum(), 2)

    def test_positive_graph_uses_only_positive_training_edges(self):
        pairs = np.array([[0, 1], [1, 2], [2, 3], [0, 3]], dtype=np.int64)
        labels = np.array([1, 0, 1, 1], dtype=np.int64)
        train_idx = np.array([0, 1, 2], dtype=np.int64)

        graph = prepare.build_positive_graph(pairs, labels, train_idx, num_nodes=4)

        self.assertEqual(graph.neighbors[0], {1})
        self.assertEqual(graph.neighbors[1], {0})
        self.assertEqual(graph.neighbors[2], {3})
        self.assertEqual(graph.neighbors[3], {2})
        self.assertNotIn(2, graph.neighbors[1])
        self.assertNotIn(3, graph.neighbors[0])

    def test_structural_features_cover_common_and_isolated_cases(self):
        graph = prepare.PositiveGraph(
            num_nodes=5,
            edges=np.array([[0, 2], [1, 2], [3, 4]], dtype=np.int64),
            neighbors=[{2}, {2}, {0, 1}, {4}, {3}],
            degrees=np.array([1, 1, 2, 1, 1], dtype=np.float32),
        )
        pairs = np.array([[0, 1], [0, 3], [0, 0]], dtype=np.int64)

        features = prepare.compute_structural_features(pairs, graph)

        self.assertEqual(features.shape, (3, prepare.STRUCTURAL_FEATURE_DIM))
        self.assertGreater(features[0, 0], 0.0)  # common neighbors
        self.assertEqual(features[1, 0], 0.0)  # no common neighbors
        self.assertTrue(np.isfinite(features).all())

    def test_write_and_validate_predictions_csv(self):
        query_ids = np.array([7, 18, 25], dtype=np.int64)
        labels = np.array([1, 0, 1], dtype=np.int64)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.csv"
            prepare.write_predictions_csv(path, query_ids, labels)
            prepare.validate_predictions_csv(path, query_ids)

            with path.open(newline="") as f:
                rows = list(csv.reader(f))

        self.assertEqual(rows[0], ["query_id", "label"])
        self.assertEqual(rows[1:], [["7", "1"], ["18", "0"], ["25", "1"]])


if __name__ == "__main__":
    unittest.main()
