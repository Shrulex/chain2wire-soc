import csv
import hashlib
import json

import pytest

from eval.score_r2_verifier_ablation import ARMS, MIN_GROUPS_PER_CLASS, _bootstrap, score
from eval.validate_r2_adjudication_intake import EXPECTED_COLUMNS


def _make_inputs(tmp_path, include_unknown=True):
    protocol = tmp_path / "protocol.md"
    protocol.write_text("synthetic fixture protocol only\n", encoding="utf-8")
    protocol_hash = hashlib.sha256(protocol.read_bytes()).hexdigest()
    intake = tmp_path / "intake.csv"
    rows = []
    for i in range(22):
        label = "malicious" if i < 10 else "benign" if i < 20 else "unknown"
        if label == "unknown" and not include_unknown:
            continue
        rows.append({
            "protocol_id": "R2-fixture", "protocol_sha256": protocol_hash,
            "execution_group_id": f"fixture-group-{i}", "case_id": f"fixture-case-{i}",
            "source_uri": f"https://example.invalid/fixture/{i}", "source_license": "FIXTURE_ONLY",
            "source_sha256": f"{i + 1:064x}", "execution_manifest_sha256": f"{i + 101:064x}",
            "ground_truth_label": label, "adjudication_basis": "FIXTURE_ONLY synthetic unit-test label",
            "label_evidence_uri": f"https://example.invalid/evidence/{i}",
            "label_evidence_sha256": f"{i + 201:064x}", "reviewer_1_id": "fixture-reviewer-a",
            "reviewer_1_label": label, "reviewer_2_id": "fixture-reviewer-b",
            "reviewer_2_label": label, "reviewers_blinded_to_verifier": "true",
            "verifier_outputs_withheld_from_labelers": "true", "adjudicator_id": "",
            "adjudicator_label": "", "split": "test",
        })
    with intake.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    attestation = tmp_path / "attestation.json"
    attestation.write_text(json.dumps({
        "custodian_id": "FIXTURE_ONLY",
        "protocol_sha256": protocol_hash,
        "intake_sha256": hashlib.sha256(intake.read_bytes()).hexdigest(),
        "source_rights_attested": True,
        "reviewer_separation_attested": True,
        "independent_label_evidence_attested": True,
        "approved_for_scoring": True,
        "fixture_only": False,
    }), encoding="utf-8")
    predictions = tmp_path / "predictions.csv"
    with predictions.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["execution_group_id", "arm", "prediction"])
        for i, row in enumerate(rows):
            for arm in ARMS:
                pred = int(row["ground_truth_label"] == "malicious")
                writer.writerow([row["execution_group_id"], arm, pred])
    return intake, protocol, attestation, predictions


def test_scoring_uses_only_custodian_attested_test_groups_and_preserves_unknown(tmp_path):
    intake, protocol, attestation, predictions = _make_inputs(tmp_path)
    report = score(intake, protocol, attestation, predictions, seed=17, resamples=200)
    assert report["scored_groups"] == 20
    assert len(report["unknown_groups_excluded_from_binary_metrics"]) == 2
    assert all(report["metrics_by_arm"][arm]["macro_f1"] == 1.0 for arm in ARMS)
    assert report["group_bootstrap_95_percentile_intervals"]["paired_delta.combined_minus_score_only.macro_f1"]["lower_95"] == 0.0


def test_scoring_fails_without_custodian_attestation(tmp_path):
    intake, protocol, attestation, predictions = _make_inputs(tmp_path)
    data = json.loads(attestation.read_text(encoding="utf-8"))
    data["approved_for_scoring"] = False
    attestation.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="approved_for_scoring"):
        score(intake, protocol, attestation, predictions, resamples=200)


def test_scoring_rejects_fixture_only_attestation(tmp_path):
    intake, protocol, attestation, predictions = _make_inputs(tmp_path)
    data = json.loads(attestation.read_text(encoding="utf-8"))
    data["fixture_only"] = True
    attestation.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="FIXTURE_ONLY"):
        score(intake, protocol, attestation, predictions, resamples=200)


def test_scoring_rejects_prediction_group_mismatch(tmp_path):
    intake, protocol, attestation, predictions = _make_inputs(tmp_path)
    predictions.write_text("execution_group_id,arm,prediction\n", encoding="utf-8")
    with pytest.raises(ValueError, match="prediction groups"):
        score(intake, protocol, attestation, predictions, resamples=200)


def test_group_bootstrap_is_class_stratified_and_reproducible(tmp_path):
    intake, protocol, attestation, predictions = _make_inputs(tmp_path)
    first = score(intake, protocol, attestation, predictions, seed=91, resamples=200)
    second = score(intake, protocol, attestation, predictions, seed=91, resamples=200)

    method = first["bootstrap_method"]
    assert method["sampling"] == "class-stratified cluster bootstrap with replacement"
    assert method["minimum_groups_per_class"] == MIN_GROUPS_PER_CLASS == 10
    assert method["class_group_counts_preserved"] == {"malicious": 10, "benign": 10}
    assert method["paired"] is True
    assert first["group_bootstrap_95_percentile_intervals"] == second["group_bootstrap_95_percentile_intervals"]
    assert first["group_bootstrap_95_percentile_intervals"][
        "paired_delta.combined_minus_score_only.macro_f1"
    ]["valid_resamples"] == 200


def test_group_bootstrap_rejects_fewer_than_minimum_independent_groups_per_class():
    predictions = {arm: 0 for arm in ARMS}
    groups = [("only-malicious", 1, predictions), ("only-benign", 0, predictions)]
    with pytest.raises(ValueError, match="at least 10 independent groups per class"):
        _bootstrap(groups, seed=91, resamples=200)
