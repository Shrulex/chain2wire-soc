"""Verify a pinned public SigmaHQ rule with the constrained production compiler."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from services.ingestion.sigma import compile_sigma_rule

UPSTREAM_COMMIT = "97a340da810a1dc0a0f937caf462c912a9923528"
UPSTREAM_PATH = "rules/windows/builtin/security/win_security_susp_failed_logon_reasons.yml"
UPSTREAM_GIT_BLOB_SHA1 = "f9f0a753dc59c8fb3f4fdc9147e3a1beb3b52651"
EXPECTED_RULE_ID = "9eb99343-d336-4020-a3cd-67f3819e68ee"
EXPECTED_TITLE = "Account Tampering - Suspicious Failed Logon Reasons"


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def verify_rule(path: str | Path) -> dict[str, Any]:
    data = Path(path).read_bytes()
    if len(data) > 16 * 1024:
        raise ValueError("pinned Sigma rule exceeds the 16 KiB importer boundary")
    object_id = git_blob_sha1(data)
    if object_id != UPSTREAM_GIT_BLOB_SHA1:
        raise ValueError(
            "SigmaHQ reference rule bytes differ from the pinned Git object: "
            f"expected {UPSTREAM_GIT_BLOB_SHA1}, received {object_id}"
        )
    compiled = compile_sigma_rule(data.decode("utf-8"))
    if compiled.rule_id != EXPECTED_RULE_ID or compiled.title != EXPECTED_TITLE:
        raise ValueError("pinned SigmaHQ rule metadata differs from the expected reference")
    return {
        "status": "passed",
        "source_repository": "SigmaHQ/sigma",
        "source_commit": UPSTREAM_COMMIT,
        "source_path": UPSTREAM_PATH,
        "git_blob_sha1": object_id,
        "rule_id": compiled.rule_id,
        "title": compiled.title,
        "level": compiled.level,
        "status_label": compiled.status,
        "selection_names": sorted(compiled.selections),
        "condition_supported": True,
        "purpose": "single upstream Sigma rule subset compatibility only; not detection evaluation",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("rule")
    parser.add_argument("--report")
    args = parser.parse_args()
    result = verify_rule(args.rule)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.report:
        output = Path(args.report)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
