from __future__ import annotations

import hashlib
import json
import zipfile

import pytest

pytest.importorskip("sklearn")

from eval.cam_lds_grouped_baseline import _metrics, _micro_macro_f1_fast, load_samples, run_grouped_baseline


def _fixture(tmp_path):
    archive_path = tmp_path / "fixture.zip"
    manifest_path = tmp_path / "manifest.json"
    steps = []
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for group_index, group in enumerate(("variant_a", "variant_b", "variant_c")):
            for class_index, (technique, name, token) in enumerate((
                ("T1000", "Alpha technique", "alpha"),
                ("T2000", "Beta technique", "beta"),
            )):
                step_key = f"{group}-{class_index}"
                victim_path = f"steps/{step_key}/victim/audit.log"
                attacker_path = f"steps/{step_key}/attacker/commands.log"
                wazuh_path = f"steps/{step_key}/victim/alerts.json"
                victim = (
                    f"shared audit process execution telemetry network connection "
                    f"common record {token} operation\n"
                ).encode()
                attacker = b"attacker-only-secret-command-that-must-never-be-a-feature\n"
                wazuh = b'{"rule":{"attack_id":"T1000"},"description":"Alpha technique"}\n'
                archive.writestr(victim_path, victim)
                archive.writestr(attacker_path, attacker)
                archive.writestr(wazuh_path, wazuh)
                files = []
                for path, raw, source, attacker_host in (
                    (victim_path, victim, "auditd", False),
                    (attacker_path, attacker, "text_log", True),
                    (wazuh_path, wazuh, "wazuh", False),
                ):
                    files.append({
                        "path": path,
                        "sha256": hashlib.sha256(raw).hexdigest(),
                        "size_bytes": len(raw),
                        "source": source,
                        "extension": ".log" if path.endswith(".log") else ".json",
                        "is_attacker_host": attacker_host,
                    })
                steps.append({
                    "step_key": step_key,
                    "scenario_variant": group,
                    "technique_ids": [technique],
                    "technique_names": {technique: name},
                    "files": files,
                })
    manifest_path.write_text(json.dumps({
        "dataset_id": "cam-lds-v2",
        "steps": steps,
    }), encoding="utf-8")
    return archive_path, manifest_path


def test_load_samples_excludes_attacker_and_label_bearing_wazuh(tmp_path):
    archive, manifest = _fixture(tmp_path)
    texts, structured, labels, groups, audit = load_samples(archive, manifest)

    assert len(texts) == 6
    assert len(structured) == len(labels) == len(groups) == 6
    assert "attacker-only-secret-command" not in "\n".join(texts)
    assert "attack_id" not in "\n".join(texts)
    assert audit["attacker_host_files_excluded"] == 6
    assert audit["wazuh_label_bearing_files_excluded"] == 6
    assert audit["verified_files_read"] == 6
    assert set(groups) == {"variant_a", "variant_b", "variant_c"}


def test_grouped_baseline_has_disjoint_splits_and_aggregate_metrics(tmp_path):
    archive, manifest = _fixture(tmp_path)
    report = run_grouped_baseline(
        archive,
        manifest,
        folds=3,
        seed=17,
        bootstrap_samples=20,
    )

    assert report["split"]["group_disjoint_per_fold"] is True
    assert report["split"]["scenario_group_count"] == 3
    assert report["split"]["step_count"] == 6
    assert "L2-normalized per sample" in report["feature_policy"]["structured"]
    assert "unit L2 norm" in report["feature_policy"]["combined_scaling"]
    assert all("test_labels_absent_from_training" in fold for fold in report["folds"])
    assert len(report["folds"]) == 3
    for fold in report["folds"]:
        assert not set(fold["train_scenario_groups"]).intersection(fold["test_scenario_groups"])
    for model in ("text_only", "structured_only", "combined"):
        metrics = report["results"][model]["metrics"]
        assert 0.0 <= metrics["micro_f1"] <= 1.0
        assert 0.0 <= metrics["macro_f1"] <= 1.0
        assert "group_bootstrap_95_ci" in report["results"][model]
    assert len(report["combined_per_technique"]) == 2
    assert "false-positive rate" in report["interpretation_boundary"]


def test_rejects_manifest_with_modified_archive_member(tmp_path):
    archive, manifest = _fixture(tmp_path)
    with zipfile.ZipFile(archive, "a", compression=zipfile.ZIP_DEFLATED) as handle:
        handle.writestr("steps/variant_a-0/victim/audit.log", b"tampered\n")
    try:
        load_samples(archive, manifest)
    except ValueError as exc:
        assert "SHA-256 or size mismatch" in str(exc)
    else:
        raise AssertionError("modified archive member must be rejected")


def test_fast_group_bootstrap_metric_matches_full_metric():
    import numpy as np

    truth = np.asarray([[1, 0, 1], [0, 1, 0], [1, 1, 0]], dtype=np.int8)
    scores = np.asarray([[0.5, -0.2, 0.1], [-0.1, 0.4, -0.3], [0.2, 0.1, -0.2]])
    full = _metrics(truth, scores)
    micro, macro = _micro_macro_f1_fast(truth, scores)
    assert micro == pytest.approx(full["micro_f1"])
    assert macro == pytest.approx(full["macro_f1"])
