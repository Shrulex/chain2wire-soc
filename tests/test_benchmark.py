import hashlib
import json
import pytest

from eval.benchmark import (
    compute_metrics, group_bootstrap_intervals, load_predictions,
    run_benchmark, select_threshold, validate_chronological_splits,
)


def _manifest(path):
    path.write_text(json.dumps({
        "manifest_schema_version": "2.0.0",
        "dataset_id": "fixture-v1",
        "release": "test-release",
        "source_url": "https://example.invalid/fixture",
        "license": "CC0-1.0",
        "license_verified": True,
        "labels_verified": True,
        "dataset_sha256": hashlib.sha256(b"fixture dataset").hexdigest(),
        "feature_version": "test-feature-1",
        "label_policy": "explicit fixture binary labels",
        "license_review": {
            "approved": True,
            "license_expression": "CC0-1.0",
            "basis": "test fixture rights basis",
            "approval_reference": "TEST-LICENSE-001",
            "reviewed_by": "license-reviewer-a",
            "reviewed_at": "2026-12-16T08:00:00Z",
            "approved_uses": ["training", "evaluation"],
            "evidence_url": "https://example.invalid/license-review",
            "evidence_sha256": "a" * 64,
        },
        "label_provenance": {
            "label_source": "two independent test annotators",
            "annotation_protocol": "test fixture annotation protocol",
            "adjudication_policy": "resolve disagreements by independent adjudication",
            "review_reference": "TEST-LABEL-001",
            "reviewed_by": "label-review-coordinator",
            "reviewed_at": "2026-12-16T08:05:00Z",
            "independent_reviewers": ["reviewer-a", "reviewer-b"],
            "inter_rater_agreement": 0.91,
            "agreement_metric": "cohens_kappa",
            "agreement_threshold": 0.8,
            "positive_label_definition": "fixture positive class definition",
            "negative_label_definition": "fixture negative class definition; not inferred from missing labels",
            "unknown_policy": "preserve_unknown_and_exclude_from_binary_scoring",
            "evidence_url": "https://example.invalid/label-review",
            "evidence_sha256": "b" * 64,
        },
    }), encoding="utf-8")


def _rows():
    result = []
    partitions = {
        "train": [
            ("tr-1", 0, 0.1), ("tr-2", 1, 0.9),
            ("tr-3", 0, 0.2), ("tr-4", 1, 0.8),
        ],
        "validation": [
            ("va-1", 0, 0.2), ("va-2", 1, 0.8),
            ("va-3", 0, 0.4), ("va-4", 1, 0.9),
        ],
        "test": [
            ("te-1", 0, 0.1), ("te-2", 1, 0.9),
            ("te-3", 0, 0.3), ("te-4", 1, 0.7),
        ],
    }
    for split, groups in partitions.items():
        for group, label, score in groups:
            result.append({
                "sample_id": f"{split}-{group}", "group_id": group,
                "dataset_id": "fixture-v1", "dataset_sha256": hashlib.sha256(b"fixture dataset").hexdigest(), "split": split,
                "label": label, "score": score, "model_id": "fixture-model",
                "source_commit": "a" * 40, "family": "network",
            })
    return result


def _write_rows(path, data):
    path.write_text("".join(json.dumps(row) + "\n" for row in data), encoding="utf-8")


def test_metrics_perfect_separation():
    metrics = compute_metrics([0, 1, 0, 1], [0.1, 0.9, 0.2, 0.8], 0.5)
    assert metrics["tp"] == 2 and metrics["tn"] == 2
    assert metrics["fp"] == 0 and metrics["fn"] == 0
    assert metrics["average_precision"] == 1.0
    assert metrics["roc_auc"] == 1.0
    assert metrics["f1"] == 1.0


def test_threshold_uses_validation_scores_and_target_recall():
    selected = select_threshold([0, 1, 0, 1], [0.2, 0.8, 0.4, 0.6], 1.0)
    assert selected["threshold"] == 0.6
    assert selected["validation_recall"] == 1.0


def test_loader_rejects_group_leakage(tmp_path):
    data = _rows()
    data[0]["group_id"] = "shared"
    data[4]["group_id"] = "shared"
    path = tmp_path / "predictions.jsonl"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="group leakage"):
        load_predictions(path, "fixture-v1", hashlib.sha256(b"fixture dataset").hexdigest())


def test_loader_rejects_duplicate_ids_and_non_finite_scores(tmp_path):
    data = _rows()
    data[1]["sample_id"] = data[0]["sample_id"]
    path = tmp_path / "predictions.jsonl"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="duplicate sample_id"):
        load_predictions(path, "fixture-v1", hashlib.sha256(b"fixture dataset").hexdigest())
    data = _rows()
    data[0]["score"] = float("nan")
    _write_rows(path, data)
    with pytest.raises(ValueError, match="finite"):
        load_predictions(path, "fixture-v1", hashlib.sha256(b"fixture dataset").hexdigest())


def test_loader_rejects_unverified_manifest(tmp_path):
    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_verified"] = False
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    from eval.benchmark import load_dataset_manifest
    with pytest.raises(ValueError, match="license_verified"):
        load_dataset_manifest(manifest)


def test_manifest_requires_structured_license_and_label_review_evidence(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload.pop("license_review")
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="license_review object"):
        load_dataset_manifest(manifest)

    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_review"]["license_expression"] = "MIT"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="must match the manifest license"):
        load_dataset_manifest(manifest)

    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_review"]["evidence_sha256"] = "not-a-hash"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="license_review.evidence_sha256"):
        load_dataset_manifest(manifest)


def test_manifest_requires_timezone_aware_review_timestamps(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_review"]["reviewed_at"] = "2026-12-16T08:00:00"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="license_review.reviewed_at must include a timezone"):
        load_dataset_manifest(manifest)


def test_manifest_requires_two_distinct_label_reviewers_and_negative_semantics(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["label_provenance"]["independent_reviewers"] = ["same-reviewer", "same-reviewer"]
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="at least two independent reviewers"):
        load_dataset_manifest(manifest)

    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["label_provenance"].pop("negative_label_definition")
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="negative_label_definition"):
        load_dataset_manifest(manifest)


def test_evaluation_only_license_does_not_authorise_training(tmp_path):
    from eval.benchmark import load_dataset_manifest, validate_training_dataset_manifest

    manifest = tmp_path / "manifest.json"
    dataset = tmp_path / "graphs.jsonl"
    dataset.write_bytes(b"fixture dataset")
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_review"]["approved_uses"] = ["evaluation"]
    manifest.write_text(json.dumps(payload), encoding="utf-8")

    loaded, _ = load_dataset_manifest(manifest)
    assert loaded["license_review"]["approved_uses"] == ["evaluation"]
    with pytest.raises(ValueError, match="does not permit training"):
        validate_training_dataset_manifest(manifest, dataset, "fixture-v1")


def test_benchmark_report_preserves_review_provenance(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    _write_rows(predictions, _rows())
    result = run_benchmark(
        predictions, manifest, source_commit="a" * 40,
        target_recall=1.0, bootstrap_iterations=20, seed=3,
    )
    assert result["dataset"]["manifest_schema_version"] == "2.0.0"
    assert result["dataset"]["license_review"]["approval_reference"] == "TEST-LICENSE-001"
    assert result["dataset"]["label_provenance"]["review_reference"] == "TEST-LABEL-001"


def test_manifest_requires_https_review_evidence_and_named_agreement_metric(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["label_provenance"]["evidence_url"] = "http://example.invalid/label-review"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="must be an HTTPS reference"):
        load_dataset_manifest(manifest)

    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["label_provenance"].pop("agreement_metric")
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="agreement_metric"):
        load_dataset_manifest(manifest)


def test_manifest_requires_explicit_evaluation_permission(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["license_review"]["approved_uses"] = ["training"]
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="explicitly permit evaluation"):
        load_dataset_manifest(manifest)


def test_manifest_rejects_inter_rater_agreement_below_review_threshold(tmp_path):
    from eval.benchmark import load_dataset_manifest

    manifest = tmp_path / "manifest.json"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["label_provenance"]["inter_rater_agreement"] = 0.71
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="below its declared threshold"):
        load_dataset_manifest(manifest)



def test_benchmark_records_held_out_test_and_group_bootstrap(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    _write_rows(predictions, _rows())
    result = run_benchmark(
        predictions, manifest, source_commit="a" * 40,
        target_recall=1.0, bootstrap_iterations=50, seed=123,
    )
    test_metrics = result["held_out_test"]["metrics"]
    # Validation's highest threshold with 100% recall is 0.8. A test positive
    # at 0.7 must remain a false negative; the test threshold is never retuned.
    assert result["threshold_selection"]["threshold"] == 0.8
    assert test_metrics["f1"] == pytest.approx(2 / 3)
    assert test_metrics["recall"] == 0.5
    assert test_metrics["fn"] == 1
    assert result["held_out_test"]["group_bootstrap"]["valid_iterations"] == 50
    assert result["split_integrity"]["test_used_for_model_or_threshold_selection"] is False
    assert result["input"]["groups_by_split"]["test"] == 4
    assert result["input"]["prediction_source_commit"] == "a" * 40
    assert result["input"]["independent_groups_by_split_and_label"] == {
        "train": {"0": 2, "1": 2},
        "validation": {"0": 2, "1": 2},
        "test": {"0": 2, "1": 2},
    }
    assert result["split_integrity"]["minimum_independent_groups_per_class_per_split"] == 2


def test_group_bootstrap_is_reproducible():
    rows = [
        {"group_id": "a", "label": 0, "score": 0.1},
        {"group_id": "b", "label": 1, "score": 0.9},
        {"group_id": "c", "label": 0, "score": 0.2},
        {"group_id": "d", "label": 1, "score": 0.8},
    ]
    first = group_bootstrap_intervals(rows, 0.5, iterations=40, seed=7)
    second = group_bootstrap_intervals(rows, 0.5, iterations=40, seed=7)
    assert first == second


def test_average_precision_handles_tied_scores_without_order_bias():
    from eval.benchmark import _average_precision
    assert _average_precision([1, 0], [0.5, 0.5]) == 0.5
    assert _average_precision([0, 1], [0.5, 0.5]) == 0.5


def test_loader_rejects_prediction_dataset_hash_mismatch(tmp_path):
    data = _rows()
    data[0]["dataset_sha256"] = "0" * 64
    path = tmp_path / "predictions.jsonl"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="dataset_sha256"):
        load_predictions(
            path, "fixture-v1", hashlib.sha256(b"fixture dataset").hexdigest()
        )


def test_training_admission_requires_reviewed_manifest_and_exact_dataset_hash(tmp_path):
    from eval.benchmark import validate_training_dataset_manifest

    manifest = tmp_path / "manifest.json"
    dataset = tmp_path / "graphs.jsonl"
    dataset.write_bytes(b"fixture dataset")
    _manifest(manifest)
    approved, manifest_sha256 = validate_training_dataset_manifest(
        manifest, dataset, "fixture-v1"
    )
    assert approved["dataset_id"] == "fixture-v1"
    assert len(manifest_sha256) == 64

    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["labels_verified"] = False
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="labels_verified"):
        validate_training_dataset_manifest(manifest, dataset, "fixture-v1")


def test_training_admission_rejects_dataset_hash_mismatch(tmp_path):
    from eval.benchmark import validate_training_dataset_manifest

    manifest = tmp_path / "manifest.json"
    dataset = tmp_path / "graphs.jsonl"
    dataset.write_bytes(b"different graph dataset")
    _manifest(manifest)
    with pytest.raises(ValueError, match="SHA-256"):
        validate_training_dataset_manifest(manifest, dataset, "fixture-v1")

def test_loader_rejects_class_with_only_one_independent_group_per_split(tmp_path):
    data = _rows()
    # Keep the two positive training samples in the same leakage group.
    data[3]["group_id"] = data[1]["group_id"]
    path = tmp_path / "one-positive-group.jsonl"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="at least two independent groups"):
        load_predictions(
            path,
            "fixture-v1",
            hashlib.sha256(b"fixture dataset").hexdigest(),
        )


def test_benchmark_rejects_prediction_source_commit_mismatch(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    _write_rows(predictions, _rows())

    with pytest.raises(ValueError, match="source_commit does not match"):
        run_benchmark(
            predictions,
            manifest,
            source_commit="b" * 40,
            target_recall=1.0,
            bootstrap_iterations=20,
        )


def test_loader_rejects_missing_or_malformed_source_commit(tmp_path):
    data = _rows()
    data[0].pop("source_commit")
    path = tmp_path / "missing-source-commit.jsonl"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="source_commit"):
        load_predictions(
            path,
            "fixture-v1",
            hashlib.sha256(b"fixture dataset").hexdigest(),
        )

    data = _rows()
    data[0]["source_commit"] = "not-a-git-sha"
    _write_rows(path, data)
    with pytest.raises(ValueError, match="source_commit"):
        load_predictions(
            path,
            "fixture-v1",
            hashlib.sha256(b"fixture dataset").hexdigest(),
        )

def test_metrics_include_probability_calibration_scores():
    metrics = compute_metrics([0, 1, 0, 1], [0.1, 0.9, 0.2, 0.8], 0.5)
    assert metrics["brier_score"] == pytest.approx(0.025)
    assert metrics["expected_calibration_error"] == pytest.approx(0.15)
    assert metrics["calibration_bins"] == 10


def test_benchmark_reports_held_out_family_slices_without_test_tuning(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    rows = _rows()
    rows[8]["family"] = "dns"
    rows[9]["family"] = "dns"
    rows[10]["family"] = "dns"
    rows[11]["family"] = "dns"
    _write_rows(predictions, rows)
    result = run_benchmark(
        predictions, manifest, source_commit="a" * 40,
        target_recall=1.0, bootstrap_iterations=30, seed=7,
    )
    slices = result["held_out_test"]["family_slices"]["slices"]
    assert slices["dns"]["status"] == "reported"
    assert slices["dns"]["metrics"]["samples"] == 4
    assert slices["dns"]["independent_groups_by_label"] == {"0": 2, "1": 2}
    assert result["held_out_test"]["family_slices"]["threshold_source"] == "validation"


def test_family_slice_with_insufficient_groups_is_not_scored():
    from eval.benchmark import summarize_family_slices

    rows = [
        {"family": "rare", "group_id": "one", "label": 0, "score": 0.1},
        {"family": "rare", "group_id": "two", "label": 1, "score": 0.9},
    ]
    result = summarize_family_slices(rows, 0.5)
    rare = result["slices"]["rare"]
    assert rare["status"] == "insufficient_independent_group_support"
    assert rare["metrics"] is None


def test_chronological_split_audit_accepts_strict_order():
    rows = []
    for split, day in (("train", 1), ("validation", 2), ("test", 3)):
        for index, label in enumerate((0, 1)):
            rows.append({
                "split": split,
                "timestamp": f"2026-12-0{day}T0{index}:00:00+00:00",
            })
    result = validate_chronological_splits(rows)
    assert result["chronological"] is True
    assert result["timestamp_field"] == "timestamp"


def test_chronological_split_audit_rejects_overlap_and_missing_time():
    rows = [
        {"split": "train", "timestamp": "2026-12-01T00:00:00Z"},
        {"split": "validation", "timestamp": "2026-12-02T00:00:00Z"},
        {"split": "test", "timestamp": "2026-12-02T00:00:00Z"},
    ]
    with pytest.raises(ValueError, match="chronological split leakage"):
        validate_chronological_splits(rows)

    rows[-1].pop("timestamp")
    with pytest.raises(ValueError, match="requires timestamp"):
        validate_chronological_splits(rows)


def test_chronological_split_audit_rejects_naive_timestamps():
    rows = [
        {"split": "train", "timestamp": "2026-12-01T00:00:00"},
        {"split": "validation", "timestamp": "2026-12-02T00:00:00Z"},
        {"split": "test", "timestamp": "2026-12-03T00:00:00Z"},
    ]
    with pytest.raises(ValueError, match="include a timezone"):
        validate_chronological_splits(rows)


def test_chronological_mode_is_opt_in_and_recorded_in_benchmark(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["evaluation_protocol"] = {"temporal_order_required": True}
    manifest.write_text(json.dumps(payload), encoding="utf-8")

    rows = _rows()
    for row in rows:
        day = {"train": "01", "validation": "02", "test": "03"}[row["split"]]
        row["timestamp"] = f"2026-12-{day}T12:00:00Z"
    _write_rows(predictions, rows)

    result = run_benchmark(
        predictions, manifest, source_commit="a" * 40,
        target_recall=1.0, bootstrap_iterations=20, seed=11,
    )
    audit = result["split_integrity"]["temporal_audit"]
    assert audit["chronological"] is True
    assert audit["strict_order"].startswith("max(train)")


def test_chronological_mode_rejects_non_chronological_dataset(tmp_path):
    manifest = tmp_path / "manifest.json"
    predictions = tmp_path / "predictions.jsonl"
    _manifest(manifest)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["evaluation_protocol"] = {"temporal_order_required": True}
    manifest.write_text(json.dumps(payload), encoding="utf-8")

    rows = _rows()
    for row in rows:
        row["timestamp"] = "2026-12-02T12:00:00Z"
    _write_rows(predictions, rows)
    with pytest.raises(ValueError, match="chronological split leakage"):
        run_benchmark(
            predictions, manifest, source_commit="a" * 40,
            target_recall=1.0, bootstrap_iterations=20, seed=11,
        )
