"""Admission-gated evaluation for authorised real-world telemetry datasets.

This module intentionally refuses synthetic/demo corpora. It does not fetch
external data and does not mark a manifest approved on the user's behalf.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eval.benchmark import (
    load_dataset_manifest,
    load_predictions,
    run_benchmark,
    sha256_file,
    summarize_latency,
)


def validate_real_telemetry_manifest(
    manifest_path: str | Path,
    dataset_path: str | Path,
) -> tuple[dict[str, Any], str]:
    manifest, manifest_digest = load_dataset_manifest(manifest_path)
    if manifest.get("dataset_kind") != "real_telemetry":
        raise ValueError("real-telemetry evaluation rejects synthetic/demo datasets")
    if manifest.get("authorised_use") is not True:
        raise ValueError("manifest must explicitly attest authorised_use=true")

    approval = manifest.get("authorisation_review")
    if not isinstance(approval, dict):
        raise ValueError("manifest requires an authorisation_review object")
    for field in ("basis", "approval_reference", "reviewed_by", "reviewed_at"):
        value = approval.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"authorisation_review.{field} must be a non-empty string")
    if approval.get("approved") is not True:
        raise ValueError("authorisation review must explicitly set approved=true")

    labels = manifest.get("label_provenance")
    if not isinstance(labels, dict):
        raise ValueError("manifest requires a label_provenance object")
    for field in ("label_source", "annotation_protocol", "adjudication_policy", "review_reference"):
        value = labels.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"label_provenance.{field} must be a non-empty string")
    reviewers = labels.get("independent_reviewers")
    if (
        not isinstance(reviewers, list)
        or len(reviewers) < 2
        or any(not isinstance(item, str) or not item.strip() for item in reviewers)
        or len({item.strip() for item in reviewers}) < 2
    ):
        raise ValueError("label provenance must identify at least two independent reviewers")
    agreement = labels.get("inter_rater_agreement")
    if isinstance(agreement, bool) or not isinstance(agreement, (int, float)):
        raise ValueError("label provenance requires a numeric inter_rater_agreement")
    if not math.isfinite(float(agreement)) or not 0.0 <= float(agreement) <= 1.0:
        raise ValueError("inter_rater_agreement must be finite and between 0 and 1")

    dataset = Path(dataset_path)
    if not dataset.is_file():
        raise ValueError("authorised real telemetry dataset file does not exist")
    actual_hash = sha256_file(dataset)
    if manifest["dataset_sha256"] != actual_hash:
        raise ValueError("real telemetry file SHA-256 does not match the reviewed manifest")

    # Base validation enforces explicit license_verified and labels_verified.
    return manifest, manifest_digest


def run_real_telemetry_benchmark(
    predictions_path: str | Path,
    manifest_path: str | Path,
    dataset_path: str | Path,
    *,
    source_commit: str,
    target_recall: float = 0.90,
    bootstrap_iterations: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    manifest, manifest_digest = validate_real_telemetry_manifest(manifest_path, dataset_path)
    predictions = load_predictions(
        predictions_path,
        manifest["dataset_id"],
        manifest["dataset_sha256"],
    )
    missing_latency = [
        row["sample_id"] for row in predictions
        if row.get("inference_latency_ms") is None
    ]
    if missing_latency:
        raise ValueError(
            "real-telemetry benchmark requires measured inference_latency_ms for every prediction row"
        )
    if manifest.get("temporal_split_policy") != "strict_chronological":
        raise ValueError("real-telemetry manifest must declare temporal_split_policy=strict_chronological")

    split_times: dict[str, list[datetime]] = {"train": [], "validation": [], "test": []}
    for row in predictions:
        raw_timestamp = row.get("timestamp")
        if not isinstance(raw_timestamp, str) or not raw_timestamp.strip():
            raise ValueError("real-telemetry predictions require an ISO-8601 timestamp for every row")
        try:
            parsed_timestamp = datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("real-telemetry prediction timestamp is invalid") from exc
        if parsed_timestamp.tzinfo is None or parsed_timestamp.utcoffset() is None:
            raise ValueError("real-telemetry prediction timestamp must include a timezone")
        split_times[row["split"]].append(parsed_timestamp.astimezone(timezone.utc))
    if not (
        max(split_times["train"]) < min(split_times["validation"])
        and max(split_times["validation"]) < min(split_times["test"])
    ):
        raise ValueError("real-telemetry splits must be strictly chronological and non-overlapping")

    result = run_benchmark(
        predictions_path,
        manifest_path,
        source_commit=source_commit,
        target_recall=target_recall,
        bootstrap_iterations=bootstrap_iterations,
        seed=seed,
    )
    test_rows = [row for row in predictions if row["split"] == "test"]
    result["benchmark_version"] = "m7-real-telemetry-gated-0.1.0"
    result["dataset"].update({
        "dataset_kind": "real_telemetry",
        "authorised_use": True,
        "authorisation_review": manifest["authorisation_review"],
        "license_review": manifest["license_review"],
        "label_provenance": manifest["label_provenance"],
        "source_file_sha256": sha256_file(dataset_path),
        "manifest_sha256": manifest_digest,
    })
    result["held_out_test"]["inference_latency"] = summarize_latency(test_rows)
    result["split_integrity"]["temporal_ordered"] = True
    result["evaluation_gate"] = {
        "passed": True,
        "synthetic_data_rejected": True,
        "authorised_use_attested": True,
        "license_verified": True,
        "labels_verified": True,
        "group_disjoint_splits": result["split_integrity"]["group_disjoint"],
        "latency_measured_for_every_prediction": True,
        "note": "This gate validates the reviewed manifest and input structure; it does not independently verify the source owner's licence or annotation claims.",
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate a reviewed authorised real-telemetry dataset with held-out accuracy and latency metrics."
    )
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", default="artifacts/real-telemetry/benchmark.json")
    parser.add_argument("--target-recall", type=float, default=0.90)
    parser.add_argument("--bootstrap-iterations", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    result = run_real_telemetry_benchmark(
        args.predictions,
        args.manifest,
        args.dataset,
        source_commit=args.source_commit,
        target_recall=args.target_recall,
        bootstrap_iterations=args.bootstrap_iterations,
        seed=args.seed,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "evaluated",
        "output": str(output),
        "test_metrics": result["held_out_test"]["metrics"],
        "latency": result["held_out_test"]["inference_latency"],
        "dataset_id": result["dataset"]["dataset_id"],
        "dataset_kind": result["dataset"]["dataset_kind"],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
