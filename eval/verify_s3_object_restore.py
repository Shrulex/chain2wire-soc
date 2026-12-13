"""Run an isolated LIVE S3 backup/delete-marker/restore drill.

The synthetic test uses the restricted LIVE app role for backup and restore.
A root-authenticated Silo utility container places a delete marker on the raw
test object to simulate logical object loss. This is not off-host recovery.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

PROJECT = "chain2wire-live-ci"
COMPOSE = [
    "docker", "compose",
    "--project-name", PROJECT,
    "--env-file", ".env.live",
    "-f", "docker-compose.yml",
    "-f", "compose.live.yaml",
    "--profile", "live",
]
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")


def expected_raw_key(sha256: str) -> str:
    if not _SHA256.fullmatch(sha256):
        raise ValueError("raw object SHA-256 must be 64 lowercase hexadecimal characters")
    return f"LIVE/raw/sha256/{sha256[:2]}/{sha256}"


def expected_evidence_key(sha256: str) -> str:
    if not _SHA256.fullmatch(sha256):
        raise ValueError("backup SHA-256 must be 64 lowercase hexadecimal characters")
    return f"LIVE/evidence/sha256/{sha256[:2]}/{sha256}"


def validate_live_raw_reference(
    raw_object: dict[str, Any],
    *,
    expected_bucket: str,
    max_bytes: int = 10 * 1024 * 1024,
) -> tuple[str, str, int]:
    if not _BUCKET.fullmatch(expected_bucket):
        raise ValueError("LIVE raw bucket name is invalid")
    if raw_object.get("bucket") != expected_bucket:
        raise ValueError("raw object belongs to an unexpected bucket")
    sha256 = raw_object.get("sha256")
    key = raw_object.get("key")
    size_bytes = raw_object.get("size_bytes")
    if not isinstance(sha256, str) or not _SHA256.fullmatch(sha256):
        raise ValueError("raw object SHA-256 is invalid")
    if not isinstance(key, str) or key != expected_raw_key(sha256):
        raise ValueError("raw object key is not the canonical LIVE content-addressed path")
    if (
        isinstance(size_bytes, bool)
        or not isinstance(size_bytes, int)
        or not 1 <= size_bytes <= max_bytes
    ):
        raise ValueError("raw object size is outside the allowed verification bound")
    if max_bytes < 1:
        raise ValueError("LIVE object size bound must be positive")
    return key, sha256, size_bytes


def _run(command: list[str], *, label: str, timeout: int = 90) -> str:
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout)[-1800:]
        raise RuntimeError(f"{label} failed: {detail}")
    return result.stdout.strip()


def _run_worker(
    operation: str,
    raw_key: str,
    backup_key: str | None,
    sha256: str,
    size_bytes: int,
) -> dict[str, Any]:
    command = [
        *COMPOSE,
        "exec", "-T", "live-api",
        "python", "-m", "eval.s3_object_restore_worker",
        operation,
        raw_key,
    ]
    if backup_key is not None:
        command.append(backup_key)
    command.extend([sha256, str(size_bytes)])
    output = _run(command, label=f"LIVE application-role S3 {operation}", timeout=60)
    try:
        value = json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"LIVE S3 {operation} returned invalid JSON: {output[-1000:]}"
        ) from exc
    if not isinstance(value, dict) or value.get("passed") is not True:
        raise RuntimeError(f"LIVE S3 {operation} did not report success: {value!r}")
    return value


def _place_delete_marker(raw_key: str) -> None:
    # SOURCE_KEY is already restricted to the canonical path and lowercase hex
    # digest before it is supplied as an environment value, never shell syntax.
    script = r'''set -eu
mc alias set live http://live-minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
source="live/$LIVE_RAW_BUCKET/$SOURCE_KEY"
mc stat "$source" >/dev/null
mc rm --force "$source" >/dev/null
if mc stat "$source" >/dev/null 2>&1; then
  echo "LIVE raw object remains visible after the delete-marker simulation" >&2
  exit 1
fi
echo "DELETE_MARKER_CONFIRMED"
'''
    command = [
        *COMPOSE,
        "run", "--rm", "--no-deps",
        "--entrypoint", "/bin/sh",
        "-e", "SOURCE_KEY=" + raw_key,
        "live-storage-init",
        "-c", script,
    ]
    output = _run(
        command,
        label="Silo synthetic raw-object delete-marker simulation",
        timeout=60,
    )
    if "DELETE_MARKER_CONFIRMED" not in output:
        raise RuntimeError("Silo did not confirm the synthetic raw-object delete marker")


def verify() -> dict[str, Any]:
    artifact_path = Path("artifacts/compose-runtime/live.json")
    if not artifact_path.is_file():
        raise RuntimeError("LIVE runtime evidence file is missing; run LIVE ingestion smoke first")
    result = json.loads(artifact_path.read_text(encoding="utf-8"))
    raw_object = result.get("raw_object")
    if not isinstance(raw_object, dict):
        raise RuntimeError("LIVE runtime evidence is missing the original raw-object reference")

    settings: dict[str, str] = {}
    for line in Path(".env.live").read_text(encoding="utf-8").splitlines():
        if line and not line.lstrip().startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            settings[key] = value

    raw_bucket = settings.get("LIVE_RAW_BUCKET", "chain2wire-live-raw")
    evidence_bucket = settings.get("LIVE_EVIDENCE_BUCKET", "chain2wire-live-evidence")
    max_bytes = int(settings.get("LIVE_MAX_UPLOAD_BYTES", "10485760"))
    raw_key, sha256, size_bytes = validate_live_raw_reference(
        raw_object,
        expected_bucket=raw_bucket,
        max_bytes=max_bytes,
    )
    backup_key = expected_evidence_key(sha256)

    backup_report = _run_worker("backup", raw_key, None, sha256, size_bytes)
    if (
        backup_report.get("backup_bucket") != evidence_bucket
        or backup_report.get("backup_key") != backup_key
        or backup_report.get("sha256") != sha256
        or backup_report.get("size_bytes") != size_bytes
    ):
        raise RuntimeError("LIVE backup worker returned a noncanonical evidence backup")

    _place_delete_marker(raw_key)
    restore_report = _run_worker("restore", raw_key, backup_key, sha256, size_bytes)
    if (
        restore_report.get("restored_bucket") != raw_bucket
        or restore_report.get("restored_key") != raw_key
        or restore_report.get("sha256") != sha256
        or restore_report.get("size_bytes") != size_bytes
    ):
        raise RuntimeError("LIVE application role did not restore the original raw object")

    report = {
        "passed": True,
        "mode": "LIVE",
        "source_bucket": raw_bucket,
        "source_key": raw_key,
        "backup_bucket": evidence_bucket,
        "backup_key": backup_key,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "delete_marker_confirmed": True,
        "application_role_restored_original_key": True,
        "backup": backup_report,
        "restore": restore_report,
        "scope": (
            "ephemeral LIVE Silo object store only; not an off-host backup, "
            "PITR or disaster-recovery exercise"
        ),
    }
    output = Path("artifacts/compose-runtime/live-s3-restore.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


def main() -> None:
    report = verify()
    if report.get("passed") is not True:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
