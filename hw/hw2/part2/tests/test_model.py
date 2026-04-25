import unittest

import numpy as np
import torch

from tests._legacy_stubs import install_prepare_import_stubs

install_prepare_import_stubs()
import prepare


def load_train_api(testcase):
    with open("train.py", encoding="utf-8") as f:
        source = f.read()
    required = ["class NCNLinkPredictor", "def common_neighbor_mean", "def train_one_epoch"]
    missing = [name for name in required if name not in source]
    if missing:
        testcase.fail(f"train.py does not define NCN pipeline API: {missing}")
    import train

    return train.NCNLinkPredictor, train.common_neighbor_mean, train.train_one_epoch


class NCNModelTest(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(0)
        self.graph = prepare.PositiveGraph(
            num_nodes=5,
            edges=np.array([[0, 2], [1, 2], [2, 3]], dtype=np.int64),
            neighbors=[{2}, {2}, {0, 1, 3}, {2}, set()],
            degrees=np.array([1, 1, 3, 1, 0], dtype=np.float32),
        )

    def test_forward_returns_one_logit_per_pair(self):
        NCNLinkPredictor, _, _ = load_train_api(self)
        model = NCNLinkPredictor(num_nodes=5, embedding_dim=8, hidden_dim=16, structural_dim=prepare.STRUCTURAL_FEATURE_DIM)
        pairs = torch.tensor([[0, 1], [0, 4]], dtype=torch.long)
        structural = torch.zeros((2, prepare.STRUCTURAL_FEATURE_DIM), dtype=torch.float32)

        logits = model(pairs, self.graph, structural)

        self.assertEqual(tuple(logits.shape), (2,))
        self.assertTrue(torch.isfinite(logits).all())

    def test_common_neighbor_mean_zero_when_no_common_neighbors(self):
        _, common_neighbor_mean, _ = load_train_api(self)
        z = torch.arange(40, dtype=torch.float32).view(5, 8)
        pairs = torch.tensor([[0, 1], [0, 4]], dtype=torch.long)

        agg = common_neighbor_mean(z, pairs, self.graph)

        self.assertTrue(torch.equal(agg[0], z[2]))
        self.assertTrue(torch.equal(agg[1], torch.zeros(8)))

    def test_train_one_epoch_produces_finite_loss(self):
        NCNLinkPredictor, _, train_one_epoch = load_train_api(self)
        model = NCNLinkPredictor(num_nodes=5, embedding_dim=8, hidden_dim=16, structural_dim=prepare.STRUCTURAL_FEATURE_DIM)
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
        pairs_np = np.array([[0, 1], [0, 4], [1, 3], [3, 4]], dtype=np.int64)
        labels_np = np.array([1, 0, 1, 0], dtype=np.int64)
        structural_np = prepare.compute_structural_features(pairs_np, self.graph)

        loss = train_one_epoch(
            model=model,
            optimizer=optimizer,
            pairs=torch.tensor(pairs_np, dtype=torch.long),
            labels=torch.tensor(labels_np, dtype=torch.float32),
            structural=torch.tensor(structural_np, dtype=torch.float32),
            graph=self.graph,
            batch_size=2,
            device=torch.device("cpu"),
        )

        self.assertTrue(np.isfinite(loss))


if __name__ == "__main__":
    unittest.main()
