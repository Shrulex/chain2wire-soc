import hashlib
import pytest
from services.soc.sbom import SbomPackage
from eval.match_sbom_openssf import load_verified_records, match_packages
from pathlib import Path

def test_exact_version_malicious_package_match_is_candidate_only_without_registry_proof():
    package = SbomPackage("pecko", "1.0.1", "npm", "pkg:npm/pecko@1.0.1", "pkg-pecko")
    report = {
        "report_id": "MAL-2024-88",
        "label": "reported_malicious_by_openssf",
        "label_semantics": "upstream report; analyst interpretation required",
        "package": {"ecosystem": "npm", "name": "pecko"},
        "affected_versions": ["1.0.1"],
        "source_path": "npm/pecko/MAL-2024-88.json",
        "source_sha256": "a" * 64,
        "summary": "Malicious package report",
        "details": "Observed suspicious behaviour",
        "references": ["https://example.org/report"],
    }
    parsed = {"format": "cyclonedx", "document_sha256": "b" * 64, "package_count": 1, "packages": [package]}
    result = match_packages(parsed, [report], operator_confirms_public_registry=False)
    assert result["candidate_match_count"] == 1
    assert result["matches"][0]["upstream_report_id"] == "MAL-2024-88"
    assert result["matches"][0]["public_registry_provenance"] == "unknown_not_proven_by_sbom"
    assert result["matches"][0]["analyst_review_required"] is True
    assert result["incident_created"] is False

def test_wrong_version_does_not_match():
    package = SbomPackage("pecko", "1.0.2", "npm", "pkg:npm/pecko@1.0.2", None)
    report = {
        "report_id": "MAL-2024-88",
        "label": "reported_malicious_by_openssf",
        "label_semantics": "upstream report; analyst interpretation required",
        "package": {"ecosystem": "npm", "name": "pecko"},
        "affected_versions": ["1.0.1"],
        "source_path": "npm/pecko/MAL-2024-88.json",
        "source_sha256": "a" * 64,
    }
    parsed = {"format": "spdx", "document_sha256": "b" * 64, "package_count": 1, "packages": [package]}
    result = match_packages(parsed, [report], operator_confirms_public_registry=False)
    assert result["candidate_match_count"] == 0


def test_case_sensitive_maven_package_name_is_not_casefolded():
    package = SbomPackage(
        "org.example:Widget", "1.0.0", "Maven",
        "pkg:maven/org.example/Widget@1.0.0", None,
    )
    report = {
        "report_id": "MAL-2026-20",
        "label": "reported_malicious_by_openssf",
        "label_semantics": "upstream report; analyst interpretation required",
        "package": {"ecosystem": "Maven", "name": "org.example:widget"},
        "affected_versions": ["1.0.0"],
        "source_path": "maven/org.example/widget/MAL-2026-20.json",
        "source_sha256": "a" * 64,
    }
    parsed = {
        "format": "cyclonedx", "document_sha256": "b" * 64,
        "package_count": 1, "packages": [package],
    }
    result = match_packages(parsed, [report], operator_confirms_public_registry=False)
    assert result["candidate_match_count"] == 0


def test_matcher_loads_only_digest_verified_jsonl(tmp_path):
    raw = b'{"report_id":"MAL-2024-88"}\\n'
    dataset_path = tmp_path / "packages.jsonl"
    dataset_path.write_bytes(raw)
    manifest = {"curated_records_sha256": hashlib.sha256(raw).hexdigest()}
    assert load_verified_records(dataset_path, manifest) == [
        {"report_id": "MAL-2024-88"}
    ]

    dataset_path.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="digest"):
        load_verified_records(dataset_path, manifest)


def test_matcher_rejects_missing_dataset_digest(tmp_path):
    dataset_path = tmp_path / "packages.jsonl"
    dataset_path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="missing a valid"):
        load_verified_records(dataset_path, {})
