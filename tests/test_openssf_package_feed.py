from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.openssf_malicious_dataset import (
    SOURCE_COMMIT,
    admit_dataset,
    write_dataset,
)
from services.soc.openssf_package_feed import (
    OpenSSFFeedError,
    load_verified_openssf_corpus,
    sync_openssf_dataset,
)
from services.soc.store import SQLiteSocStore


LICENSE = "Apache License\nVersion 2.0, January 2004\n"


def _report(report_id: str, package: str, versions: list[str]) -> dict:
    return {
        "id": report_id,
        "schema_version": "1.7.4",
        "summary": f"Malicious package report for {package}",
        "details": "Pinned upstream report details",
        "affected": [{
            "package": {"ecosystem": "npm", "name": package},
            "versions": versions,
        }],
        "references": [{"type": "WEB", "url": "https://example.org/advisory"}],
    }


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _corpus(tmp_path: Path) -> tuple[Path, Path, Path]:
    active = tmp_path / "upstream" / "osv" / "malicious"
    withdrawn = tmp_path / "upstream" / "osv" / "withdrawn"
    license_path = tmp_path / "upstream" / "LICENSE"
    license_path.parent.mkdir(parents=True)
    license_path.write_text(LICENSE, encoding="utf-8")
    _write_json(
        active / "npm" / "pecko" / "MAL-2024-88.json",
        _report("MAL-2024-88", "pecko", ["1.0.1"]),
    )
    _write_json(
        active / "npm" / "ycs" / "MAL-2024-1063.json",
        _report("MAL-2024-1063", "ycs", ["3.9.9", "4.1.0"]),
    )
    _write_json(
        withdrawn / "npm" / "pwn" / "MAL-2024-2904.json",
        _report("MAL-2024-2904", "pwn", ["1.0.0"]),
    )
    records, manifest = admit_dataset(
        active,
        repository_commit=SOURCE_COMMIT,
        license_path=license_path,
        withdrawn_root=withdrawn,
    )
    output = tmp_path / "admitted"
    written = write_dataset(records, manifest, output)
    return (
        Path(written["records_path"]),
        Path(written["manifest_path"]),
        Path(written["source_hashes_path"]),
    )


def test_verified_corpus_imports_exact_version_context_and_not_benign_absence(tmp_path):
    dataset, manifest, source_hashes = _corpus(tmp_path)
    records, metadata = load_verified_openssf_corpus(dataset, manifest, source_hashes)
    assert metadata["report_count"] == 2
    assert metadata["package_version_count"] == 3
    assert {row["report_id"] for row in records} == {"MAL-2024-88", "MAL-2024-1063"}

    store = SQLiteSocStore()
    try:
        imported = sync_openssf_dataset(store, dataset, manifest, source_hashes)
        assert imported["imported"] is True
        assert imported["source_commit"] == SOURCE_COMMIT
        assert imported["report_count"] == 2
        assert imported["package_version_count"] == 3

        exact = store.lookup_openssf_malicious_package(
            ecosystem="npm", name="pecko", version="1.0.1"
        )
        assert exact["matched"] is True
        assert exact["status"] == "source_listed_exact_version"
        assert exact["reports"][0]["report_id"] == "MAL-2024-88"
        assert exact["registry_provenance"] == "unknown_not_proven_by_sbom"
        assert exact["analyst_review_required"] is True

        other_version = store.lookup_openssf_malicious_package(
            ecosystem="npm", name="pecko", version="1.0.2"
        )
        assert other_version["matched"] is False
        assert other_version["status"] == "package_listed_other_versions"
        assert "not a clean bill" in other_version["note"]

        absent = store.lookup_openssf_malicious_package(
            ecosystem="npm", name="not-in-corpus", version="1.0.0"
        )
        assert absent["matched"] is False
        assert absent["status"] == "not_listed_in_source"
        assert "inconclusive" in absent["note"]

        assert store.list_incidents() == []
    finally:
        store.close()


def test_corrupt_dataset_does_not_replace_last_known_good_snapshot(tmp_path):
    dataset, manifest, source_hashes = _corpus(tmp_path)
    store = SQLiteSocStore()
    try:
        sync_openssf_dataset(store, dataset, manifest, source_hashes)
        before = store.lookup_openssf_malicious_package(
            ecosystem="npm", name="pecko", version="1.0.1"
        )
        dataset.write_bytes(dataset.read_bytes() + b" ")
        with pytest.raises(OpenSSFFeedError, match="digest"):
            sync_openssf_dataset(store, dataset, manifest, source_hashes)
        after = store.lookup_openssf_malicious_package(
            ecosystem="npm", name="pecko", version="1.0.1"
        )
        assert after == before
    finally:
        store.close()


def test_manifest_source_hash_linkage_is_required(tmp_path):
    dataset, manifest, source_hashes = _corpus(tmp_path)
    raw = dataset.read_text(encoding="utf-8")
    row = json.loads(raw.splitlines()[0])
    row["source_sha256"] = "0" * 64
    dataset.write_text(json.dumps(row) + "\n" + "\n".join(raw.splitlines()[1:]) + "\n", encoding="utf-8")
    manifest_value = json.loads(manifest.read_text(encoding="utf-8"))
    import hashlib
    manifest_value["curated_records_sha256"] = hashlib.sha256(dataset.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(manifest_value), encoding="utf-8")

    # Update only the outer manifest hash correctly; the per-report source link must still fail.
    with pytest.raises(OpenSSFFeedError, match="source hash"):
        load_verified_openssf_corpus(dataset, manifest, source_hashes)


def test_check_only_cli_does_not_require_or_create_a_database(tmp_path, capsys):
    dataset, manifest, source_hashes = _corpus(tmp_path)
    from services.soc.openssf_package_feed import main

    status = main([
        "--dataset-jsonl", str(dataset),
        "--manifest", str(manifest),
        "--source-hashes", str(source_hashes),
        "--check-only",
    ])
    output = json.loads(capsys.readouterr().out)
    assert status == 0
    assert output["status"] == "verified_not_imported"
    assert output["report_count"] == 2
