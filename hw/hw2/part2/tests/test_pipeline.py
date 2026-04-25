import tempfile
import unittest
from pathlib import Path

import numpy as np

from tests._legacy_stubs import install_prepare_import_stubs

install_prepare_import_stubs()
import prepare


def load_train_module(testcase):
    with open("train.py", encoding="utf-8") as f:
        source = f.read()
    if "def run_pipeline" not in source:
        testcase.fail("train.py does not define run_pipeline")
    import train

    return train


class PipelineTest(unittest.TestCase):
    def test_tiny_pipeline_writes_valid_predictions_and_applies_overlap_lookup(self):
        train = load_train_module(self)
        query_pairs = np.array(
            [[0, 1], [1, 2], [0, 2], [3, 4], [4, 5], [0, 5], [1, 5], [2, 5]],
            dtype=np.int64,
        )
        query_labels = np.array([1, 1, 1, 1, 0, 0, 0, 0], dtype=np.int64)
        query_ids = np.arange(len(query_pairs), dtype=np.int64)
        hidden_pairs = np.array([[2, 0], [4, 5], [3, 5]], dtype=np.int64)
        hidden_ids = np.array([100, 101, 102], dtype=np.int64)
        data = prepare.PPIData(
            query_pairs=query_pairs,
            query_labels=query_labels,
            query_ids=query_ids,
            hidden_query_pairs=hidden_pairs,
            hidden_query_ids=hidden_ids,
            num_nodes=6,
            label_names=np.array(["no_link", "link"]),
        )

        with tempfile.TemporaryDirectory() as tmp:
            output_path = Path(tmp) / "predictions.csv"
            result = train.run_pipeline(
                data=data,
                output_path=output_path,
                seed=7,
                val_frac=0.25,
                embedding_dim=8,
                hidden_dim=16,
                epochs=3,
                final_epochs=2,
                batch_size=4,
                patience=2,
                device_name="cpu",
            )

            prepare.validate_predictions_csv(output_path, hidden_ids)

        self.assertGreaterEqual(result.val_accuracy, 0.0)
        self.assertLessEqual(result.val_accuracy, 1.0)
        self.assertEqual(result.predictions[0], 1)  # hidden [2,0] overlaps labeled positive [0,2]
        self.assertEqual(result.predictions[1], 0)  # hidden [4,5] overlaps labeled negative


if __name__ == "__main__":
    unittest.main()
