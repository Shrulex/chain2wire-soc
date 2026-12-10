"""Unit tests for the synthetic cross-source correlation stress harness."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from eval.run_correlation_stress import (
    BASELINES,
    evaluate,
    generate_pairs,
    predict_pair,
    write_report,
)


class CorrelationStressTests(unittest.TestCase):
    def test_generator_is_deterministic_for_fixed_seed(self) -> None:
        self.assertEqual(generate_pairs(seed=7, replicates=2),
                         generate_pairs(seed=7, replicates=2))

    def test_generator_is_balanced_and_covers_every_condition(self) -> None:
        pairs = generate_pairs(seed=42, replicates=3)
        self.assertEqual(len(pairs), 3 * 20)
        self.assertEqual(sum(p["ground_truth_link"] for p in pairs), 3 * 10)
        self.assertEqual(sum(not p["ground_truth_link"] for p in pairs), 3 * 10)
        self.assertEqual(len({p["condition"] for p in pairs}), 20)

    def test_explicit_ids_survive_nat_rewrite(self) -> None:
        pair = next(p for p in generate_pairs(replicates=1)
                    if p["condition"] == "nat_rewritten_linked")
        self.assertNotEqual(pair["left"]["network_5tuple"],
                            pair["right"]["network_5tuple"])
        self.assertTrue(predict_pair(pair, 30)["explicit_identifier"])
        self.assertFalse(predict_pair(pair, 30)["tuple_only"])

    def test_explicit_ids_survive_clock_skew_and_delayed_telemetry(self) -> None:
        by_condition = {p["condition"]: p for p in generate_pairs(replicates=1)}
        for condition in ("clock_skew_linked", "delayed_telemetry_linked"):
            with self.subTest(condition=condition):
                prediction = predict_pair(by_condition[condition], 30)
                self.assertTrue(prediction["explicit_identifier"])
                self.assertTrue(prediction["tuple_only"])
                self.assertFalse(prediction["tuple_time_window"])

    def test_exact_evidence_reference_can_link_without_shared_identity_fields(self) -> None:
        pair = next(p for p in generate_pairs(replicates=1)
                    if p["condition"] == "evidence_reference_linked")
        self.assertEqual(pair["left"]["pr_id"] == pair["right"]["pr_id"], False)
        self.assertTrue(predict_pair(pair, 30)["explicit_identifier"])

    def test_partial_ids_really_omit_weak_fields_instead_of_conflicting(self) -> None:
        pair = next(p for p in generate_pairs(replicates=1)
                    if p["condition"] == "partial_ids_linked")
        for side in ("left", "right"):
            self.assertNotIn("pr_id", pair[side])
            self.assertNotIn("commit_sha", pair[side])
        strict = predict_pair(pair, 30)["build_container_conflict_aware"]
        self.assertTrue(strict)

    def test_build_or_container_alone_can_link_when_other_strong_field_is_missing(self) -> None:
        by_condition = {p["condition"]: p for p in generate_pairs(replicates=1)}
        self.assertTrue(predict_pair(by_condition["build_only_linked"], 30)
                        ["build_container_conflict_aware"])
        self.assertTrue(predict_pair(by_condition["container_only_linked"], 30)
                        ["build_container_conflict_aware"])

    def test_build_container_policy_rejects_strong_identity_conflicts(self) -> None:
        by_condition = {p["condition"]: p for p in generate_pairs(replicates=1)}
        for condition in (
            "reused_container_id_unrelated",
            "shared_commit_distinct_build_unrelated",
            "shared_build_distinct_container_unrelated",
            "shared_evidence_conflicting_strong_ids_unrelated",
        ):
            with self.subTest(condition=condition):
                pair = by_condition[condition]
                self.assertFalse(pair["ground_truth_link"])
                self.assertFalse(predict_pair(pair, 30)["build_container_conflict_aware"])

    def test_build_container_policy_rejects_weak_id_only_without_strong_or_evidence_link(self) -> None:
        pair = next(p for p in generate_pairs(replicates=1)
                    if p["condition"] == "shared_commit_distinct_build_unrelated")
        self.assertTrue(predict_pair(pair, 30)["explicit_identifier"])
        self.assertFalse(predict_pair(pair, 30)["build_container_conflict_aware"])

    def test_missing_lineage_is_a_false_negative_for_explicit_policy(self) -> None:
        pair = next(p for p in generate_pairs(replicates=1)
                    if p["condition"] == "missing_lineage_linked")
        self.assertTrue(pair["ground_truth_link"])
        self.assertFalse(predict_pair(pair, 30)["explicit_identifier"])
        self.assertTrue(predict_pair(pair, 30)["tuple_time_window"])

    def test_reused_ids_are_reported_as_false_links(self) -> None:
        by_condition = {p["condition"]: p for p in generate_pairs(replicates=1)}
        for condition in ("reused_container_id_unrelated",
                          "shared_commit_distinct_build_unrelated"):
            with self.subTest(condition=condition):
                pair = by_condition[condition]
                self.assertFalse(pair["ground_truth_link"])
                self.assertTrue(predict_pair(pair, 30)["explicit_identifier"])

    def test_tuple_only_overlinks_endpoint_reuse_and_time_window_reduces_it(self) -> None:
        by_condition = {p["condition"]: p for p in generate_pairs(replicates=1)}
        close = predict_pair(by_condition["endpoint_reuse_close"], 30)
        far = predict_pair(by_condition["endpoint_reuse_far"], 30)
        self.assertTrue(close["tuple_only"] and close["tuple_time_window"])
        self.assertTrue(far["tuple_only"])
        self.assertFalse(far["tuple_time_window"])

    def test_negative_controls_do_not_become_evidence_links(self) -> None:
        pairs = generate_pairs(replicates=1)
        for pair in pairs:
            prediction = predict_pair(pair, 30)
            self.assertTrue(prediction["scenario_only_negative_control"])
        unrelated = next(p for p in pairs
                         if p["condition"] == "unrelated_near_different_tuple")
        self.assertFalse(predict_pair(unrelated, 30)["explicit_identifier"])
        self.assertFalse(predict_pair(unrelated, 30)["tuple_only"])
        self.assertTrue(predict_pair(unrelated, 30)["timestamp_only_negative_control"])

    def test_expected_aggregate_confusion_counts(self) -> None:
        result = evaluate(generate_pairs(seed=42, replicates=5), 30)
        metrics = result["baseline_metrics"]
        self.assertEqual(result["pair_count"], 100)
        self.assertEqual(result["positive_pairs"], 50)
        self.assertEqual(result["negative_pairs"], 50)
        self.assertEqual((metrics["explicit_identifier"]["tp"],
                          metrics["explicit_identifier"]["fp"],
                          metrics["explicit_identifier"]["fn"],
                          metrics["explicit_identifier"]["tn"]), (45, 20, 5, 30))
        self.assertEqual((metrics["build_container_conflict_aware"]["tp"],
                          metrics["build_container_conflict_aware"]["fp"],
                          metrics["build_container_conflict_aware"]["fn"],
                          metrics["build_container_conflict_aware"]["tn"]), (45, 0, 5, 50))
        self.assertEqual((metrics["tuple_only"]["tp"], metrics["tuple_only"]["fp"],
                          metrics["tuple_only"]["fn"], metrics["tuple_only"]["tn"]),
                         (40, 25, 10, 25))
        self.assertEqual((metrics["tuple_time_window"]["tp"],
                          metrics["tuple_time_window"]["fp"],
                          metrics["tuple_time_window"]["fn"],
                          metrics["tuple_time_window"]["tn"]), (30, 10, 20, 40))
        self.assertEqual(set(metrics), set(BASELINES))

    def test_time_window_boundary_is_inclusive(self) -> None:
        pair = generate_pairs(replicates=1)[0]
        pair["right"]["timestamp_epoch_s"] = pair["left"]["timestamp_epoch_s"] + 30
        self.assertTrue(predict_pair(pair, 30)["tuple_time_window"])
        pair["right"]["timestamp_epoch_s"] += 1
        self.assertFalse(predict_pair(pair, 30)["tuple_time_window"])

    def test_invalid_inputs_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            generate_pairs(replicates=0)
        with self.assertRaises(ValueError):
            evaluate([], 30)
        with self.assertRaises(ValueError):
            evaluate(generate_pairs(replicates=1), -1)

    def test_report_writes_hashed_jsonl_and_summary(self) -> None:
        pairs = generate_pairs(seed=11, replicates=1)
        result = evaluate(pairs, 30)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            write_report(result, pairs, output)
            pair_bytes = (output / "pairs.jsonl").read_bytes()
            self.assertEqual(hashlib.sha256(pair_bytes).hexdigest(),
                             result["pair_dataset_sha256"])
            parsed = [json.loads(line) for line in pair_bytes.decode().splitlines()]
            self.assertEqual(len(parsed), 20)
            report = json.loads((output / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(report["pair_count"], 16)
            self.assertTrue((output / "summary.md").is_file())


if __name__ == "__main__":
    unittest.main()
