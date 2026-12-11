from __future__ import annotations
import json
from pathlib import Path
import pytest
from eval.openssf_malicious_dataset import DatasetAdmissionError, SOURCE_COMMIT, admit_dataset, write_dataset

LICENSE = "Apache License\nVersion 2.0, January 2004\n"

def report(report_id, *, package="pecko", ecosystem="npm", versions=None, withdrawn=None, ranges=None):
    value = {
        "id": report_id,
        "schema_version": "1.7.4",
        "summary": "Malicious code in " + package,
        "details": "Upstream report text",
        "published": "2026-01-01T00:00:00Z",
        "modified": "2026-01-02T00:00:00Z",
        "affected": [{"package": {"ecosystem": ecosystem, "name": package},
                      "versions": versions if versions is not None else ["1.0.1"]}],
        "references": [{"type": "WEB", "url": "https://example.org/report"}],
        "credits": [{"name": "OpenSSF: Package Analysis", "type": "FINDER"}],
    }
    if withdrawn:
        value["withdrawn"] = withdrawn
    if ranges is not None:
        value["affected"][0]["ranges"] = ranges
    return value

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")

def build_tree(tmp_path):
    active = tmp_path / "osv" / "malicious"
    withdrawn = tmp_path / "osv" / "withdrawn"
    license_path = tmp_path / "LICENSE"
    license_path.write_text(LICENSE, encoding="utf-8")
    write_json(active / "npm" / "pecko" / "MAL-2024-88.json", report("MAL-2024-88"))
    write_json(active / "npm" / "ycs" / "MAL-2024-1063.json", report("MAL-2024-1063", package="ycs", versions=["3.9.9", "4.1.0"]))
    write_json(active / "npm" / "range-only" / "MAL-2026-10.json", report("MAL-2026-10", package="range-only", versions=[], ranges=[{"type": "SEMVER", "events": [{"introduced": "0"}]}]))
    write_json(active / "npm" / "withdrawn" / "MAL-2026-11.json", report("MAL-2026-11", withdrawn="2026-02-01T00:00:00Z"))
    write_json(withdrawn / "npm" / "pwn" / "MAL-2024-2904.json", report("MAL-2024-2904", package="pwn", withdrawn="2024-07-01T05:16:00Z"))
    return active, withdrawn, license_path

def test_admission_keeps_exact_versioned_active_reports_and_excludes_range_only_and_withdrawn(tmp_path):
    active, withdrawn, license_path = build_tree(tmp_path)
    records, manifest = admit_dataset(active, repository_commit=SOURCE_COMMIT, license_path=license_path, withdrawn_root=withdrawn)
    assert {item["report_id"] for item in records} == {"MAL-2024-88", "MAL-2024-1063"}
    assert manifest["counts"]["reports_admitted"] == 2
    assert manifest["counts"]["withdrawn_reports_excluded"] == 1
    assert manifest["counts"]["package_version_positive_observations"] == 3
    assert any("no explicit affected versions" in reason for reason in manifest["excluded_reasons"])
    assert all(item["label"] == "reported_malicious_by_openssf" for item in records)
    assert all(item["label_semantics"] == "upstream report; analyst interpretation required" for item in records)

def test_manifest_contains_pinned_source_license_and_per_report_hashes(tmp_path):
    active, withdrawn, license_path = build_tree(tmp_path)
    records, manifest = admit_dataset(active, repository_commit=SOURCE_COMMIT, license_path=license_path, withdrawn_root=withdrawn)
    result = write_dataset(records, manifest, tmp_path / "out")
    written = json.loads(Path(result["manifest_path"]).read_text())
    hashes = json.loads(Path(result["source_hashes_path"]).read_text())
    assert written["source_commit"] == SOURCE_COMMIT
    assert written["source_license"] == "Apache-2.0"
    assert len(written["curated_records_sha256"]) == 64
    assert hashes["withdrawn_report_files"][0]["status"] == "excluded"
    assert hashes["active_report_files"][0]["source_sha256"]

@pytest.mark.parametrize(
    ("commit", "license_text", "reason"),
    [("deadbeef", LICENSE, "source commit mismatch"), (SOURCE_COMMIT, "MIT License", "Apache License 2.0")],
)
def test_admission_rejects_wrong_commit_or_license(tmp_path, commit, license_text, reason):
    active, withdrawn, license_path = build_tree(tmp_path)
    license_path.write_text(license_text)
    with pytest.raises(DatasetAdmissionError, match=reason):
        admit_dataset(active, repository_commit=commit, license_path=license_path, withdrawn_root=withdrawn)

def test_rejects_duplicate_json_keys(tmp_path):
    active, withdrawn, license_path = build_tree(tmp_path)
    duplicate = active / "npm" / "duplicate" / "MAL-2026-12.json"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text('{"id":"MAL-2026-12","id":"MAL-2026-13"}')
    records, manifest = admit_dataset(active, repository_commit=SOURCE_COMMIT, license_path=license_path, withdrawn_root=withdrawn)
    assert "duplicate JSON key" in " ".join(manifest["excluded_reasons"])
    assert "MAL-2026-12" not in {item["report_id"] for item in records}


def test_explicit_versions_are_used_without_expanding_broader_osv_ranges(tmp_path):
    active, withdrawn, license_path = build_tree(tmp_path)
    write_json(
        active / "npm" / "range-mismatch" / "MAL-2026-13.json",
        report(
            "MAL-2026-13",
            package="range-mismatch",
            versions=["1.2.3"],
            ranges=[{"type": "SEMVER", "events": [{"introduced": "0"}]}],
        ),
    )
    records, _ = admit_dataset(
        active,
        repository_commit=SOURCE_COMMIT,
        license_path=license_path,
        withdrawn_root=withdrawn,
    )
    record = next(item for item in records if item["report_id"] == "MAL-2026-13")
    assert record["affected_versions"] == ["1.2.3"]


def test_json_suffixed_directories_are_not_mistaken_for_reports(tmp_path):
    active, withdrawn, license_path = build_tree(tmp_path)
    write_json(
        active / "npm" / "eth.json" / "MAL-2026-14.json",
        report("MAL-2026-14", package="nested-package"),
    )
    records, manifest = admit_dataset(
        active,
        repository_commit=SOURCE_COMMIT,
        license_path=license_path,
        withdrawn_root=withdrawn,
    )
    assert "MAL-2026-14" in {item["report_id"] for item in records}
    assert manifest["counts"]["source_reports_seen"] == sum(
        1 for item in active.rglob("*.json") if item.is_file()
    )
