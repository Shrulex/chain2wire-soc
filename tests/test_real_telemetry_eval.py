from __future__ import annotations

import hashlib
import json

import pytest

from eval.real_telemetry import (
    run_real_telemetry_benchmark,
    validate_real_telemetry_manifest,
)


COMMIT = "a" * 40


def _dataset(tmp_path):
    path = tmp_path / "real-telemetry.jsonl"
    path.write_bytes(b"test bytes only; not a real telemetry corpus")
    return path


def _manifest(dataset, *, kind="real_telemetry"):
    return {
        "manifest_schema_version": "2.0.0",
        "dataset_id": "authorised-real-test-v1",
        "release": "reviewed-test-release",
        "source_url": "https://example.invalid/authorised-corpus",
        "license": "CC-BY-4.0",
        "license_verified": True,
        "labels_verified": True,
        "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "license_review": {
            "approved": True,
            "license_expression": "CC-BY-4.0",
            "basis": "test-only dataset licence statement",
            "approval_reference": "TEST-REAL-LICENSE-001",
            "reviewed_by": "rights-reviewer",
            "reviewed_at": "2026-12-16T08:00:00Z",
            "approved_uses": ["training", "evaluation"],
            "evidence_url": "https://example.invalid/real-license",
            "evidence_sha256": "c" * 64,
        },
        "feature_version": "features-v1",
        "label_policy": "independently adjudicated event labels",
        "dataset_kind": kind,
        "temporal_split_policy": "strict_chronological",
        "authorised_use": True,
        "authorisation_review": {
            "approved": True,
            "basis": "test-only permission record",
            "approval_reference": "TEST-PERMISSION-001",
            "reviewed_by": "reviewer-a",
            "reviewed_at": "2026-12-13T00:00:00Z",
        },
        "label_provenance": {
            "label_source": "two independent annotators",
            "annotation_protocol": "test-only protocol",
            "adjudication_policy": "review disagreements before final label",
            "review_reference": "TEST-LABEL-001",
            "reviewed_by": "label-review-coordinator",
            "reviewed_at": "2026-12-16T08:05:00Z",
            "independent_reviewers": ["analyst-a", "analyst-b"],
            "inter_rater_agreement": 0.91,
            "agreement_metric": "cohens_kappa",
            "agreement_threshold": 0.8,
            "positive_label_definition": "independently confirmed malicious event",
            "negative_label_definition": "independently reviewed non-malicious event within the defined observation window",
            "unknown_policy": "preserve_unknown_and_exclude_from_binary_scoring",
            "evidence_url": "https://example.invalid/real-labels",
            "evidence_sha256": "d" * 64,
        },
    }


def _predictions(dataset, path, *, include_latency=True):
    rows = []
    partitions = {
        "train": [("tr-0", 0, 0.1), ("tr-1", 1, 0.9), ("tr-2", 0, 0.2), ("tr-3", 1, 0.8)],
        "validation": [("va-0", 0, 0.2), ("va-1", 1, 0.9), ("va-2", 0, 0.3), ("va-3", 1, 0.8)],
        "test": [("te-0", 0, 0.1), ("te-1", 1, 0.95), ("te-2", 0, 0.2), ("te-3", 1, 0.85)],
    }
    digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
    for split, entries in partitions.items():
        for i, (group, label, score) in enumerate(entries):
            row = {
                "sample_id": f"{split}-{group}",
                "group_id": group,
                "dataset_id": "authorised-real-test-v1",
                "dataset_sha256": digest,
                "split": split,
                "label": label,
                "score": score,
                "model_id": "model-test",
                "source_commit": COMMIT,
            }
            split_day = {"train": 1, "validation": 2, "test": 3}[split]
            row["timestamp"] = f"2026-12-{split_day:02d}T0{i}:00:00+00:00"
            if include_latency:
                row["inference_latency_ms"] = float(2 + i)
            rows.append(row)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_real_telemetry_gate_rejects_synthetic_manifest(tmp_path):
    dataset = _dataset(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest(dataset, kind="synthetic")))
    with pytest.raises(ValueError, match="rejects synthetic/demo"):
        validate_real_telemetry_manifest(manifest, dataset)


def test_real_telemetry_gate_rejects_missing_authorisation(tmp_path):
    dataset = _dataset(tmp_path)
    payload = _manifest(dataset)
    payload["authorised_use"] = False
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="authorised_use"):
        validate_real_telemetry_manifest(manifest, dataset)


def test_real_telemetry_authorisation_review_requires_timezone(tmp_path):
    dataset = _dataset(tmp_path)
    payload = _manifest(dataset)
    payload["authorisation_review"]["reviewed_at"] = "2026-12-13T00:00:00"
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="authorisation_review.reviewed_at must include a timezone"):
        validate_real_telemetry_manifest(manifest, dataset)


def test_real_telemetry_gate_rejects_unreviewed_labels(tmp_path):
    dataset = _dataset(tmp_path)
    payload = _manifest(dataset)
    payload["label_provenance"]["independent_reviewers"] = ["analyst-a", "analyst-a"]
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="two independent reviewers"):
        validate_real_telemetry_manifest(manifest, dataset)


def test_real_telemetry_gate_rejects_dataset_hash_drift(tmp_path):
    dataset = _dataset(tmp_path)
    payload = _manifest(dataset)
    payload["dataset_sha256"] = "0" * 64
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="SHA-256"):
        validate_real_telemetry_manifest(manifest, dataset)


def test_real_telemetry_benchmark_reports_test_latency_and_metrics(tmp_path):
    dataset = _dataset(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest(dataset)))
    predictions = tmp_path / "predictions.jsonl"
    _predictions(dataset, predictions)

    result = run_real_telemetry_benchmark(
        predictions, manifest, dataset,
        source_commit=COMMIT,
        target_recall=1.0,
        bootstrap_iterations=40,
        seed=12,
    )

    assert result["evaluation_gate"]["passed"] is True
    assert result["dataset"]["dataset_kind"] == "real_telemetry"
    assert result["dataset"]["license_review"]["approval_reference"] == "TEST-REAL-LICENSE-001"
    assert result["dataset"]["label_provenance"]["negative_label_definition"].startswith("independently reviewed")
    assert result["held_out_test"]["metrics"]["recall"] == 1.0
    latency = result["held_out_test"]["inference_latency"]
    assert latency["unit"] == "milliseconds"
    assert latency["measured_samples"] == 4
    assert latency["coverage"] == 1.0
    assert latency["p50_ms"] == 3.0
    assert latency["p95_ms"] == 5.0
    assert latency["p99_ms"] == 5.0


def test_real_telemetry_benchmark_requires_latency_on_all_rows(tmp_path):
    dataset = _dataset(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest(dataset)))
    predictions = tmp_path / "predictions.jsonl"
    _predictions(dataset, predictions, include_latency=False)

    with pytest.raises(ValueError, match="requires measured inference_latency_ms"):
        run_real_telemetry_benchmark(
            predictions, manifest, dataset,
            source_commit=COMMIT,
            bootstrap_iterations=20,
        )



def test_real_telemetry_benchmark_rejects_overlapping_or_non_chronological_splits(tmp_path):
    dataset = _dataset(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest(dataset)))
    predictions = tmp_path / "predictions.jsonl"
    _predictions(dataset, predictions)

    rows = [json.loads(line) for line in predictions.read_text().splitlines()]
    rows[-1]["timestamp"] = "2026-12-01T00:00:00+00:00"
    predictions.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(ValueError, match="strictly chronological"):
        run_real_telemetry_benchmark(
            predictions, manifest, dataset,
            source_commit=COMMIT,
            bootstrap_iterations=20,
        )


def test_real_telemetry_requires_timezone_aware_timestamps(tmp_path):
    dataset = _dataset(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(_manifest(dataset)))
    predictions = tmp_path / "predictions.jsonl"
    _predictions(dataset, predictions)

    rows = [json.loads(line) for line in predictions.read_text().splitlines()]
    rows[0]["timestamp"] = "2026-12-01T00:00:00"
    predictions.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(ValueError, match="must include a timezone"):
        run_real_telemetry_benchmark(
            predictions, manifest, dataset,
            source_commit=COMMIT,
            bootstrap_iterations=20,
        )
