"""Score a verifier ablation only after independent R2 custodian admission.

This tool never creates labels. It requires the human-reviewed intake, an explicit
custodian attestation bound to both file hashes, and one prediction per test group
and arm. UNKNOWN groups are retained in counts and excluded from binary metrics.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from eval.validate_r2_adjudication_intake import validate_intake

ARMS = (
    "score_only",
    "provenance_only_plus_score",
    "deterministic_verification_only",
    "provenance_plus_deterministic_verification",
)
PREDICTION_COLUMNS = ("execution_group_id", "arm", "prediction")
METRICS = ("macro_f1", "precision", "recall", "false_positive_rate", "accuracy")
MIN_GROUPS_PER_CLASS = 10


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_predictions(path: Path) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = defaultdict(dict)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != PREDICTION_COLUMNS:
            raise ValueError("prediction CSV columns must exactly match: " + ",".join(PREDICTION_COLUMNS))
        for line, row in enumerate(reader, start=2):
            group = (row.get("execution_group_id") or "").strip()
            arm = (row.get("arm") or "").strip()
            raw = (row.get("prediction") or "").strip()
            if not group or arm not in ARMS or raw not in {"0", "1"}:
                raise ValueError(f"prediction line {line}: invalid group, arm or binary prediction")
            if arm in result[group]:
                raise ValueError(f"prediction line {line}: duplicate prediction for group/arm")
            result[group][arm] = int(raw)
    return dict(result)


def _binary_metrics(labels: list[int], predictions: list[int]) -> dict[str, float | int | None]:
    if not labels:
        return {key: None for key in METRICS} | {"n": 0, "positive": 0, "negative": 0}
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
    fn = sum(y == 1 and p == 0 for y, p in zip(labels, predictions))
    tn = sum(y == 0 and p == 0 for y, p in zip(labels, predictions))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1_positive = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    specificity = tn / (tn + fp) if tn + fp else None
    f1_negative = (2 * tn / (2 * tn + fp + fn)) if (2 * tn + fp + fn) else 0.0
    return {
        "n": len(labels), "positive": sum(labels), "negative": len(labels) - sum(labels),
        "macro_f1": (f1_positive + f1_negative) / 2,
        "precision": precision, "recall": recall,
        "false_positive_rate": (1 - specificity) if specificity is not None else None,
        "accuracy": (tp + tn) / len(labels),
    }


def _bootstrap(
    groups: list[tuple[str, int, dict[str, int]]], *, seed: int, resamples: int
) -> dict[str, dict[str, float] | None]:
    if not groups or resamples < 100:
        raise ValueError("bootstrap requires test groups and at least 100 resamples")
    positive_groups = [item for item in groups if item[1] == 1]
    negative_groups = [item for item in groups if item[1] == 0]
    if len(positive_groups) < MIN_GROUPS_PER_CLASS or len(negative_groups) < MIN_GROUPS_PER_CLASS:
        raise ValueError(
            "stratified group bootstrap requires at least "
            f"{MIN_GROUPS_PER_CLASS} independent groups per class; "
            f"received malicious={len(positive_groups)}, benign={len(negative_groups)}"
        )
    rng = random.Random(seed)
    samples: dict[str, list[float]] = {f"{arm}.{metric}": [] for arm in ARMS for metric in METRICS}
    samples["paired_delta.combined_minus_score_only.macro_f1"] = []
    for _ in range(resamples):
        # Resample independent execution groups within class, preserving the
        # observed class-group counts. Reuse this exact paired sample for all arms.
        selected = (
            [positive_groups[rng.randrange(len(positive_groups))] for _ in positive_groups]
            + [negative_groups[rng.randrange(len(negative_groups))] for _ in negative_groups]
        )
        labels = [item[1] for item in selected]
        arm_scores: dict[str, dict[str, Any]] = {}
        for arm in ARMS:
            predictions = [item[2][arm] for item in selected]
            arm_scores[arm] = _binary_metrics(labels, predictions)
            for metric in METRICS:
                value = arm_scores[arm][metric]
                if value is not None:
                    samples[f"{arm}.{metric}"].append(float(value))
        combined = arm_scores["provenance_plus_deterministic_verification"]["macro_f1"]
        baseline = arm_scores["score_only"]["macro_f1"]
        if combined is not None and baseline is not None:
            samples["paired_delta.combined_minus_score_only.macro_f1"].append(float(combined) - float(baseline))
    intervals: dict[str, dict[str, float] | None] = {}
    for name, values in samples.items():
        if not values:
            intervals[name] = None
            continue
        values.sort()
        low = values[int(0.025 * (len(values) - 1))]
        high = values[int(0.975 * (len(values) - 1))]
        intervals[name] = {"lower_95": low, "upper_95": high, "valid_resamples": len(values)}
    return intervals


def score(intake_path: Path, protocol_path: Path, attestation_path: Path,
          predictions_path: Path, *, seed: int = 20261227, resamples: int = 2000) -> dict[str, Any]:
    intake_report = validate_intake(intake_path, protocol_path)
    if intake_report["admission_decision"] != "NOT_ADMITTED":
        raise ValueError("unexpected intake validator state")
    protocol_hash, intake_hash = sha256(protocol_path), sha256(intake_path)
    attestation = json.loads(attestation_path.read_text(encoding="utf-8"))
    if attestation.get("fixture_only") is True:
        raise ValueError("FIXTURE_ONLY attestation cannot authorize research scoring")
    required = {
        "custodian_id": bool(attestation.get("custodian_id")),
        "protocol_sha256": attestation.get("protocol_sha256") == protocol_hash,
        "intake_sha256": attestation.get("intake_sha256") == intake_hash,
        "source_rights_attested": attestation.get("source_rights_attested") is True,
        "reviewer_separation_attested": attestation.get("reviewer_separation_attested") is True,
        "independent_label_evidence_attested": attestation.get("independent_label_evidence_attested") is True,
        "approved_for_scoring": attestation.get("approved_for_scoring") is True,
    }
    failed = [key for key, passed in required.items() if not passed]
    if failed:
        raise ValueError("custodian attestation missing/invalid fields: " + ", ".join(failed))

    with intake_path.open("r", encoding="utf-8-sig", newline="") as handle:
        intake_rows = list(csv.DictReader(handle))
    test_rows = [row for row in intake_rows if row.get("split") == "test"]
    test_by_group = {row["execution_group_id"]: row for row in test_rows}
    if len(test_by_group) != len(test_rows):
        raise ValueError("test split must contain one independently admitted row per execution group")
    predictions = _read_predictions(predictions_path)
    expected_groups = set(test_by_group)
    if set(predictions) != expected_groups:
        raise ValueError("prediction groups must exactly match the frozen test execution groups")
    for group, arms in predictions.items():
        if set(arms) != set(ARMS):
            raise ValueError(f"test group {group} must have exactly one prediction for every frozen arm")

    unknown_groups = sorted(group for group, row in test_by_group.items()
                            if row["ground_truth_label"] == "unknown")
    scored_groups = [
        (group, 1 if row["ground_truth_label"] == "malicious" else 0, predictions[group])
        for group, row in sorted(test_by_group.items())
        if row["ground_truth_label"] in {"malicious", "benign"}
    ]
    if not scored_groups:
        raise ValueError("no independently admitted malicious/benign test groups to score")
    labels = [item[1] for item in scored_groups]
    if set(labels) != {0, 1}:
        raise ValueError("test split must contain both independently adjudicated classes")
    metrics = {
        arm: _binary_metrics(labels, [item[2][arm] for item in scored_groups])
        for arm in ARMS
    }
    return {
        "protocol_sha256": protocol_hash,
        "intake_sha256": intake_hash,
        "prediction_sha256": sha256(predictions_path),
        "custodian_id": attestation["custodian_id"],
        "split": "test",
        "independent_test_groups_total": len(test_rows),
        "scored_groups": len(scored_groups),
        "unknown_groups_excluded_from_binary_metrics": unknown_groups,
        "metrics_by_arm": metrics,
        "group_bootstrap_95_percentile_intervals": _bootstrap(
            scored_groups, seed=seed, resamples=resamples
        ),
        "bootstrap_method": {
            "unit": "independent execution group",
            "sampling": "class-stratified cluster bootstrap with replacement",
            "minimum_groups_per_class": MIN_GROUPS_PER_CLASS,
            "class_group_counts_preserved": {
                "malicious": sum(item[1] == 1 for item in scored_groups),
                "benign": sum(item[1] == 0 for item in scored_groups),
            },
            "paired": True,
            "resamples": resamples,
            "seed": seed,
        },
        "paired_comparison": "same class-stratified resampled execution groups for all arms; combined minus score_only macro-F1",
        "limitations": [
            "this script scores only custodian-attested, independently adjudicated test labels",
            "unknown labels are not coerced to benign and are excluded from binary metrics",
            "bootstrap unit is the independent execution group, not events or repeated runs",
            "the script cannot authenticate reviewer identities; the independent custodian attestation is an external trust boundary",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intake", type=Path, default=Path("docs/research/R2_INDEPENDENT_ADJUDICATION_TEMPLATE.csv"))
    parser.add_argument("--protocol", type=Path, default=Path("docs/research/R2_INDEPENDENT_ADJUDICATION_PROTOCOL.md"))
    parser.add_argument("--attestation", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/research/r2-scoring-report.json"))
    parser.add_argument("--seed", type=int, default=20261227)
    parser.add_argument("--resamples", type=int, default=2000)
    args = parser.parse_args()
    report = score(args.intake, args.protocol, args.attestation, args.predictions,
                   seed=args.seed, resamples=args.resamples)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
