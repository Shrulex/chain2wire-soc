from __future__ import annotations

import unittest

import numpy as np

from eval.cam_lds_benchmark import _make_splits, _ranking_metrics, normalize_log_text


class CamLdsBenchmarkUnitTests(unittest.TestCase):
    def test_normalizer_removes_direct_label_and_volatile_identifiers(self) -> None:
        normalized = normalize_log_text(
            "2026-12-23T10:20:30Z 10.0.0.8 T1059.001 "
            "550e8400-e29b-41d4-a716-446655440000 deadbeefdeadbeef"
        )
        self.assertIn("attackid", normalized)
        self.assertIn("timestamp", normalized)
        self.assertIn("ipaddr", normalized)
        self.assertNotIn("T1059.001", normalized)
        self.assertNotIn("10.0.0.8", normalized)

    def test_variant_and_template_group_splits_are_disjoint(self) -> None:
        groups = ["v1", "v1", "v2", "v2", "v3", "v3", "v4", "v4", "v5", "v5"]
        splits = _make_splits("variant_group_5fold", groups)
        self.assertEqual(len(splits), 5)
        for train, test in splits:
            self.assertFalse(set(np.asarray(groups)[train]) & set(np.asarray(groups)[test]))

    def test_scenario_leave_one_out_has_one_scenario_per_test_fold(self) -> None:
        groups = ["1", "1", "2", "2", "3", "3"]
        splits = _make_splits("leave_one_scenario_out", groups)
        self.assertEqual(len(splits), 3)
        for _, test in splits:
            self.assertEqual(len(set(np.asarray(groups)[test])), 1)

    def test_ranking_metrics_rewards_true_label_at_top(self) -> None:
        scores = np.array([[0.9, 0.2, -0.1], [0.1, 0.8, 0.2]])
        truth = np.array([[1, 0, 0], [0, 0, 1]])
        metrics = _ranking_metrics(scores, truth)
        self.assertEqual(metrics["top_1"], 0.5)
        self.assertEqual(metrics["top_5"], 1.0)
        self.assertGreater(metrics["mrr"], 0.5)


if __name__ == "__main__":
    unittest.main()
