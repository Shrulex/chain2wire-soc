"""Assert real pinned OpenSSF report identities are present in the admitted corpus."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from eval.openssf_malicious_dataset import SOURCE_COMMIT, DATASET_ID

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--dataset-jsonl", required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    if manifest.get("source_commit") != SOURCE_COMMIT or manifest.get("dataset_id") != DATASET_ID:
        raise SystemExit("admitted corpus source identity does not match pinned OpenSSF repository")
    rows = [
        json.loads(line)
        for line in Path(args.dataset_jsonl).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {row["report_id"]: row for row in rows}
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
