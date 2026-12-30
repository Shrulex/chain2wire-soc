"""Compare SynthChain event-linkage counts under explicit naive timestamp policies.

This is a sensitivity report, not a second ground-truth source. It compares the
UTC-normalized candidate audit with a conservative policy that keeps naive
timestamps distinct from offset-aware timestamps.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from eval.audit_synthchain_step_event_lineage import audit


def _summarize(result: dict[str, Any]) -> dict[str, Any]:
    per_member: dict[str, Counter[str]] = {}
    for row in result.get("rows", []):
        member = row.get("source_archive_member", "UNRESOLVED_MEMBER")
        counts = per_member.setdefault(member, Counter())
        counts[row["status"]] += 1
    return {
        "status_counts": result.get("status_counts", {}),
        "exact_one_to_one_candidate_rows": result.get("exact_one_to_one_candidate_rows", 0),
        "ambiguous_rows": result.get("status_counts", {}).get("AMBIGUOUS_MULTIPLE_RAW_RECORDS", 0),
        "per_source_member": {
            member: dict(sorted(counts.items()))
            for member, counts in sorted(per_member.items())
        },
    }


def audit_sensitivity(archive_path: str, audit_path: str,
                      utc_audit_path: str | None = None) -> dict[str, Any]:
    if utc_audit_path:
        utc_result = json.loads(Path(utc_audit_path).read_text(encoding="utf-8"))
    else:
        utc_result = audit(archive_path, audit_path, naive_timestamp_policy="utc")
    distinct_result = audit(archive_path, audit_path, naive_timestamp_policy="distinct")
    utc_candidates = {
        row["step_event_row_sha256"]
        for row in utc_result["rows"] if row["status"] == "CANDIDATE_UNIQUE"
    }
    distinct_candidates = {
        row["step_event_row_sha256"]
        for row in distinct_result["rows"] if row["status"] == "CANDIDATE_UNIQUE"
    }
    return {
        "schema_version": "1.0.0",
        "archive_sha256": utc_result["archive_sha256"],
        "utc_policy": _summarize(utc_result),
        "distinct_policy": _summarize(distinct_result),
        "candidate_overlap": {
            "shared_unique_candidate_rows": len(utc_candidates & distinct_candidates),
            "utc_only_unique_candidate_rows": len(utc_candidates - distinct_candidates),
            "distinct_only_unique_candidate_rows": len(distinct_candidates - utc_candidates),
        },
        "utc_normalization_assumption": utc_result["timestamp_normalization_assumption"],
        "conservative_policy": distinct_result["timestamp_normalization_assumption"],
        "interpretation": (
            "The UTC policy treats naive ISO timestamps as UTC; the distinct policy does not "
            "equate naive and offset-aware timestamps. Any additional UTC-only links are "
            "assumption-sensitive candidates and must remain subject to independent review. "
            "This report does not establish ground truth or detector efficacy."
        ),
        "admission_decision": "NOT_ADMITTED",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--audit", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--utc-audit", help="reuse the full UTC-policy audit output from the preceding workflow step")
    args = parser.parse_args()
    result = audit_sensitivity(args.archive, args.audit, utc_audit_path=args.utc_audit)
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
