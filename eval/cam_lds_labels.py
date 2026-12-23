"""Normalize CAM-LDS AttackMate command-start records without exposing command data.

AttackMate writes a JSON record after its command execution attempt, but the
record timestamp is captured at command start and the record does not include
the command's return code. These are therefore command-start context records,
not proof of successful execution or host-level detection labels.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_ATTACKMATE_BYTES = 20 * 1024 * 1024
MAX_RECORDS = 100_000


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _timestamp(value: Any) -> dict[str, Any]:
    if not isinstance(value, str) or not value.strip():
        return {"timestamp_raw": None, "timestamp_status": "missing_or_non_string"}
    raw = value.strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return {"timestamp_raw": raw, "timestamp_status": "unparseable"}
    if parsed.tzinfo is None:
        return {
            "timestamp_raw": raw,
            "timestamp_status": "timezone_unspecified",
            "timestamp_iso": parsed.isoformat(),
            "timestamp_utc": None,
        }
    return {
        "timestamp_raw": raw,
        "timestamp_status": "timezone_aware",
        "timestamp_iso": parsed.isoformat(),
        "timestamp_utc": parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def _record_identity(archive_sha256: str, member: str, index: int, record_hash: str) -> str:
    payload = f"{archive_sha256}:{member}:{index}:{record_hash}".encode()
    return _sha256(payload)


def normalize_attackmate_archive(
    archive_path: str | Path,
    *,
    expected_md5: str | None = None,
) -> dict[str, Any]:
    path = Path(archive_path)
    if not path.is_file() or not zipfile.is_zipfile(path):
        raise ValueError("archive must be an existing ZIP file")
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            md5.update(chunk)
    archive_hash = sha256.hexdigest()
    if expected_md5 and md5.hexdigest().lower() != expected_md5.lower():
        raise ValueError("archive MD5 does not match the pinned source")

    with zipfile.ZipFile(path) as archive:
        names = [
            info.filename for info in archive.infolist()
            if not info.is_dir() and info.filename.lower().endswith("/attacker/logs/attackmate.json")
        ]
        if len(names) != 1:
            raise ValueError(f"expected exactly one AttackMate ground-truth member, found {len(names)}")
        member = names[0]
        info = archive.getinfo(member)
        if info.file_size > MAX_ATTACKMATE_BYTES:
            raise ValueError("AttackMate ground-truth member exceeds the bounded read limit")
        raw = archive.read(info)

    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("AttackMate ground truth is not UTF-8") from exc

    records: list[dict[str, Any]] = []
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            records = [parsed]
        elif isinstance(parsed, list):
            records = [item for item in parsed if isinstance(item, dict)]
        else:
            raise ValueError("AttackMate JSON document must contain an object or object list")
    except json.JSONDecodeError:
        for line_number, line in enumerate(content.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid AttackMate JSONL record at line {line_number}") from exc
            if not isinstance(item, dict):
                raise ValueError(f"AttackMate record at line {line_number} must be an object")
            records.append(item)

    if not records:
        raise ValueError("AttackMate ground truth contains no object records")
    if len(records) > MAX_RECORDS:
        raise ValueError(f"AttackMate record count exceeds limit ({MAX_RECORDS})")

    events = []
    invalid_records = []
    for index, record in enumerate(records, start=1):
        missing = [key for key in ("start-datetime", "type", "cmd", "parameters") if key not in record]
        if missing:
            invalid_records.append({"record_index": index, "missing_fields": missing})
            continue
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        record_hash = _sha256(canonical)
        command = record.get("cmd")
        params = record.get("parameters")
        event = {
            "event_id": _record_identity(archive_hash, member, index, record_hash),
            "record_index": index,
            "record_sha256": record_hash,
            "action_fingerprint": _sha256(
                json.dumps(
                    {"type": record.get("type"), "cmd": command, "parameters": params},
                    sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                    default=str,
                ).encode()
            ),
            "action_type": str(record.get("type"))[:128],
            "command_value_sha256": _sha256(str(command).encode("utf-8", errors="replace")),
            "command_value_length": len(str(command)),
            "parameter_keys": sorted(str(key) for key in params.keys())[:100] if isinstance(params, dict) else [],
            "parameter_count": len(params) if isinstance(params, dict) else None,
            "parameter_value_types": {
                str(key): type(value).__name__
                for key, value in sorted(params.items(), key=lambda item: str(item[0]))[:100]
            } if isinstance(params, dict) else {},
            **_timestamp(record.get("start-datetime")),
            "label_kind": "attackmate_command_start_context",
            "label_scope": "attack_execution_plan_or_attempt_context",
            "mitre_technique_id": None,
            "host_identity": None,
            "execution_outcome_included": False,
            "mapping_status": "requires_host_log_correlation_and_adjudication",
        }
        events.append(event)

    return {
        "normalizer_version": "cam-lds-attackmate-normalizer-0.1.0",
        "dataset_id": "cam-lds-v2",
        "source_archive": path.name,
        "source_archive_sha256": archive_hash,
        "source_archive_md5": md5.hexdigest(),
        "ground_truth_member": member,
        "ground_truth_sha256": _sha256(raw),
        "record_count": len(records),
        "normalized_event_count": len(events),
        "invalid_record_count": len(invalid_records),
        "invalid_records": invalid_records[:100],
        "events": events,
        "interpretation_boundary": (
            "AttackMate captures start-datetime before command execution and writes the JSON "
            "record after the execution attempt. The record does not contain return code or "
            "host identity. It is not proof of successful execution, a MITRE technique label, "
            "or a host log event. Do not score host-level detection from timestamp proximity alone."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--expected-md5")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = normalize_attackmate_archive(args.archive, expected_md5=args.expected_md5)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "normalization_completed",
        "source_archive": report["source_archive"],
        "normalized_event_count": report["normalized_event_count"],
        "invalid_record_count": report["invalid_record_count"],
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
