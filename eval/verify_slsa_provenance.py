"""Validate a SLSA statement's source-archive digest and expected GitHub invocation."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from eval.create_slsa_provenance import (
    BUILDER_ID,
    BUILD_TYPE,
    PREDICATE_TYPE,
    STATEMENT_TYPE,
)


def verify_statement(
    statement_path: str | Path,
    archive_path: str | Path,
    *,
    repository: str,
    commit: str,
    workflow_path: str,
    ref: str = "refs/heads/main",
) -> dict[str, Any]:
    raw = Path(statement_path).read_text(encoding="utf-8")
    lines = [line for line in raw.splitlines() if line.strip()]
    if len(lines) != 1:
        raise ValueError("provenance statement must contain exactly one JSON line")
    try:
        statement = json.loads(lines[0])
    except json.JSONDecodeError as exc:
        raise ValueError("provenance statement is not valid JSON") from exc
    if not isinstance(statement, dict) or statement.get("_type") != STATEMENT_TYPE:
        raise ValueError("unsupported in-toto statement type")
    if statement.get("predicateType") != PREDICATE_TYPE:
        raise ValueError("unsupported provenance predicate type")
    subjects = statement.get("subject")
    archive = Path(archive_path)
    if not isinstance(subjects, list) or len(subjects) != 1 or not isinstance(subjects[0], dict):
        raise ValueError("statement must contain exactly one source archive subject")
    subject = subjects[0]
    if subject.get("name") != archive.name:
        raise ValueError("statement subject name does not match the source archive")
    digest = subject.get("digest")
    if not isinstance(digest, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(digest.get("sha256", ""))):
        raise ValueError("statement subject SHA-256 digest is invalid")
    actual_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest["sha256"] != actual_digest:
        raise ValueError("source archive SHA-256 does not match the provenance statement")

    predicate = statement.get("predicate")
    if not isinstance(predicate, dict):
        raise ValueError("statement predicate is malformed")
    definition = predicate.get("buildDefinition")
    details = predicate.get("runDetails")
    if not isinstance(definition, dict) or not isinstance(details, dict):
        raise ValueError("SLSA buildDefinition or runDetails is missing")
    if definition.get("buildType") != BUILD_TYPE:
        raise ValueError("unexpected build type")
    expected_workflow = {
        "repository": repository,
        "ref": ref,
        "path": workflow_path,
    }
    external = definition.get("externalParameters")
    if not isinstance(external, dict) or external.get("workflow") != expected_workflow:
        raise ValueError("workflow identity in provenance does not match expected values")
    dependencies = definition.get("resolvedDependencies")
    expected_uri = f"git+https://github.com/{repository}@{commit.lower()}"
    if not isinstance(dependencies, list) or not any(
        isinstance(item, dict)
        and item.get("uri") == expected_uri
        and isinstance(item.get("digest"), dict)
        and item["digest"].get("gitCommit") == commit.lower()
        for item in dependencies
    ):
        raise ValueError("expected repository commit is not listed as a resolved dependency")
    builder = details.get("builder")
    if not isinstance(builder, dict) or builder.get("id") != BUILDER_ID:
        raise ValueError("unexpected provenance builder identity")
    metadata = details.get("metadata")
    if not isinstance(metadata, dict) or not isinstance(metadata.get("invocationId"), str):
        raise ValueError("provenance invocation metadata is missing")
    return {
        "status": "verified",
        "subject": archive.name,
        "sha256": actual_digest,
        "repository": repository,
        "commit": commit.lower(),
        "workflow": workflow_path,
        "invocation_id": metadata["invocationId"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--statement", required=True)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--workflow-path", required=True)
    parser.add_argument("--ref", default="refs/heads/main")
    args = parser.parse_args()
    result = verify_statement(
        args.statement,
        args.archive,
        repository=args.repository,
        commit=args.commit,
        workflow_path=args.workflow_path,
        ref=args.ref,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
