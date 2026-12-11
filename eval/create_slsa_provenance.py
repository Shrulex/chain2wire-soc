"""Create a SLSA provenance v1 predicate for a GitHub Actions source archive."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
BUILD_TYPE = "https://github.com/Attestations/GitHubActionsWorkflow@v1"
BUILDER_ID = "https://github.com/actions/runner"


def _aware_timestamp(value: str, field: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def create_statement(
    archive_path: str | Path,
    *,
    repository: str,
    commit: str,
    ref: str,
    workflow_path: str,
    event_name: str,
    run_id: str,
    run_attempt: str,
    run_url: str,
    started_on: str,
) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("repository must use OWNER/NAME form")
    if not re.fullmatch(r"[0-9a-fA-F]{40,64}", commit):
        raise ValueError("commit must be a full Git SHA")
    if ref != "refs/heads/main":
        raise ValueError("source provenance may only be generated for refs/heads/main")
    if not re.fullmatch(r"\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml", workflow_path):
        raise ValueError("workflow_path must identify a workflow inside .github/workflows")
    if event_name not in {"push", "workflow_dispatch"}:
        raise ValueError("unsupported provenance workflow event")
    if not re.fullmatch(r"[0-9]{1,20}", str(run_id)) or not re.fullmatch(r"[0-9]{1,10}", str(run_attempt)):
        raise ValueError("invalid GitHub Actions run identity")
    parsed_run = urlparse(run_url)
    expected_path = f"/{repository}/actions/runs/{run_id}"
    valid_path = parsed_run.path == expected_path or parsed_run.path.startswith(expected_path + "/attempts/")
    if (
        parsed_run.scheme != "https"
        or parsed_run.netloc != "github.com"
        or not valid_path
        or parsed_run.query
        or parsed_run.fragment
    ):
        raise ValueError("run_url must be the matching HTTPS GitHub Actions run URL")

    started = _aware_timestamp(started_on, "started_on")
    finished = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    archive = Path(archive_path)
    if not archive.is_file():
        raise ValueError("source archive does not exist")
    if archive.stat().st_size <= 0:
        raise ValueError("source archive is empty")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()

    workflow = {
        "ref": ref,
        "repository": repository,
        "path": workflow_path,
    }
    return {
        "_type": STATEMENT_TYPE,
        "subject": [
            {
                "name": archive.name,
                "digest": {"sha256": digest},
            }
        ],
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            "buildDefinition": {
                "buildType": BUILD_TYPE,
                "externalParameters": {
                    "workflow": workflow,
                    "event": event_name,
                },
                "internalParameters": {
                    "run_attempt": str(run_attempt),
                },
                "resolvedDependencies": [
                    {
                        "uri": f"git+https://github.com/{repository}@{commit.lower()}",
                        "digest": {"gitCommit": commit.lower()},
                    }
                ],
            },
            "runDetails": {
                "builder": {"id": BUILDER_ID},
                "metadata": {
                    "invocationId": run_url,
                    "startedOn": started,
                    "finishedOn": finished,
                },
                "byproducts": [],
            },
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--workflow-path", required=True)
    parser.add_argument("--event-name", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--run-attempt", required=True)
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--started-on", required=True)
    args = parser.parse_args()

    statement = create_statement(
        args.archive,
        repository=args.repository,
        commit=args.commit,
        ref=args.ref,
        workflow_path=args.workflow_path,
        event_name=args.event_name,
        run_id=args.run_id,
        run_attempt=args.run_attempt,
        run_url=args.run_url,
        started_on=args.started_on,
    )
    output = Path(args.output)
    output.write_text(
        json.dumps(statement, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "created",
        "subject": statement["subject"][0]["name"],
        "sha256": statement["subject"][0]["digest"]["sha256"],
        "repository": args.repository,
        "commit": args.commit,
        "workflow": args.workflow_path,
        "statement": str(output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
