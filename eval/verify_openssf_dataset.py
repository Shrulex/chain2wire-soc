"""Assert real pinned OpenSSF report identities are present in the admitted corpus."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

from eval.openssf_malicious_dataset import SOURCE_COMMIT, DATASET_ID

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--dataset-jsonl", required=True)
    parser.add_argument("--source-hashes", required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    if manifest.get("source_commit") != SOURCE_COMMIT or manifest.get("dataset_id") != DATASET_ID:
        raise SystemExit("admitted corpus source identity does not match pinned OpenSSF repository")
    dataset_path = Path(args.dataset_jsonl)
    source_hashes_path = Path(args.source_hashes)
    with dataset_path.open("rb") as handle:
        dataset_digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if dataset_digest != manifest.get("curated_records_sha256"):
        raise SystemExit("curated JSONL SHA-256 does not match manifest")
    with source_hashes_path.open("rb") as handle:
        source_hashes_digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if source_hashes_digest != manifest.get("source_hash_manifest_sha256"):
        raise SystemExit("source hash manifest SHA-256 does not match manifest")
    try:
        source_hashes = json.loads(source_hashes_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit("source hash manifest is not valid UTF-8 JSON") from exc
    active_hashes = {
        item.get("source_path"): item
        for item in source_hashes.get("active_report_files", [])
        if isinstance(item, dict) and isinstance(item.get("source_path"), str)
    }
    withdrawn_hashes = {
        item.get("source_path"): item
        for item in source_hashes.get("withdrawn_report_files", [])
        if isinstance(item, dict) and isinstance(item.get("source_path"), str)
    }
    expected_withdrawn_path = "npm/pwn/MAL-2024-2904.json"
    withdrawn_record = withdrawn_hashes.get(expected_withdrawn_path)
    if not withdrawn_record or withdrawn_record.get("status") != "excluded":
        raise SystemExit("known withdrawn report is missing from the excluded source hash manifest")

    by_id = {}
    seen_report_count = 0
    with dataset_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit("curated dataset contains invalid JSONL") from exc
            if not isinstance(row, dict):
                raise SystemExit("curated dataset contains a non-object record")
            seen_report_count += 1
            source_entry = active_hashes.get(row.get("source_path"))
            if (
                not source_entry
                or source_entry.get("status") != "admitted"
                or source_entry.get("source_sha256") != row.get("source_sha256")
            ):
                raise SystemExit(
                    f"source hash linkage failed for report {row.get('report_id')!r}"
                )
            report_id = row.get("report_id")
            if not isinstance(report_id, str) or report_id in by_id:
                raise SystemExit("curated dataset contains a missing or duplicate report ID")
            if report_id in {"MAL-2024-88", "MAL-2024-1063", "MAL-2026-19041"}:
                by_id[report_id] = row
    if seen_report_count != manifest.get("counts", {}).get("reports_admitted"):
        raise SystemExit("curated report count does not match manifest counts")
    expected = {
        "MAL-2024-88": ("npm", "pecko", {"1.0.1"}),
        "MAL-2024-1063": ("npm", "ycs", {"3.9.9", "4.1.0", "4.1.1"}),
        "MAL-2026-19041": ("npm", "yazxz", {"3.0.0", "5.0.0"}),
    }
    checks = {}
    for report_id, (ecosystem, name, versions) in expected.items():
        row = by_id.get(report_id)
        if row is None:
            raise SystemExit(f"expected real upstream report missing from admitted corpus: {report_id}")
        actual = (
            row["package"]["ecosystem"],
            row["package"]["name"],
            set(row["affected_versions"]),
        )
        if actual != (ecosystem, name, versions):
            raise SystemExit(f"upstream package/version identity mismatch for {report_id}: {actual!r}")
        if row.get("source_sha256") is None or len(row["source_sha256"]) != 64:
            raise SystemExit(f"source SHA-256 missing for {report_id}")
        checks[report_id] = {
            "package": ecosystem + ":" + name,
            "versions": sorted(versions),
            "source_sha256": row["source_sha256"],
        }
    if "MAL-2024-2904" in by_id:
        raise SystemExit("withdrawn upstream report MAL-2024-2904 must not be admitted")
    if manifest.get("counts", {}).get("reports_admitted", 0) < len(expected):
        raise SystemExit("admitted report count is unexpectedly small")
    print(json.dumps({
        "status": "passed",
        "source_repository": manifest["source_repository"],
        "source_commit": SOURCE_COMMIT,
        "expected_real_reports": checks,
        "withdrawn_report_excluded": "MAL-2024-2904",
        "admitted_counts": manifest["counts"],
        "scope": "upstream dataset identity and parser compatibility only; not model or detection performance",
    }, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
