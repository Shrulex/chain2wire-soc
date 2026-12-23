"""Bounded, metadata-only profiling of selected CAM-LDS log members.

Reads small prefixes directly from ZIP members. It never extracts files and never
writes raw log contents or message values to the output report.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

TEXT_SUFFIXES = {".json", ".jsonl", ".csv", ".tsv", ".log", ".xml", ".txt"}
MAX_MEMBERS_TO_PROFILE = 48
MAX_BYTES_PER_MEMBER = 64 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024
TIMESTAMP_PATTERNS = {
    "iso8601": re.compile(r"\\b\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}:\\d{2}"),
    "syslog": re.compile(r"\\b[A-Z][a-z]{2}\\s+\\d{1,2}\\s+\\d{2}:\\d{2}:\\d{2}"),
    "epoch": re.compile(r"(?<!\\d)\\d{10}(?:\\.\\d+)?(?!\\d)"),
}
SIGNATURES = {
    "ssh_auth": re.compile(r"\\b(sshd|Accepted password|Failed password|authentication failure)\\b", re.I),
    "sudo": re.compile(r"\\bsudo\\b", re.I),
    "auditd": re.compile(r"\\b(type=SYSCALL|type=EXECVE|audit\\()"),
    "suricata": re.compile(r"\\b(alert|flow_id|src_ip|dest_ip)\\b", re.I),
    "zeek": re.compile(r"\\b(conn_state|orig_bytes|resp_bytes|id\\.orig_h)\\b"),
    "wazuh": re.compile(r"\\b(rule\\s*id|agent\\s*name|full_log)\\b", re.I),
    "systemd": re.compile(r"\\b(systemd|journal)\\b", re.I),
}


def _kind(name: str) -> str:
    suffix = Path(name).suffix.lower()
    if suffix in {".json", ".jsonl"}:
        return "json"
    if suffix == ".csv":
        return "csv"
    if suffix == ".tsv":
        return "tsv"
    if suffix == ".xml":
        return "xml"
    if suffix in {".log", ".txt"}:
        return "text"
    return "other"


def _json_profile(text: str) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    encoding = "json"
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            records = [parsed]
        elif isinstance(parsed, list):
            records = [item for item in parsed if isinstance(item, dict)]
    except json.JSONDecodeError:
        encoding = "jsonl"
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                records.append(item)
    key_counts: Counter[str] = Counter()
    type_counts: dict[str, Counter[str]] = {}
    for record in records[:500]:
        for key, value in record.items():
            key_counts[str(key)] += 1
            type_counts.setdefault(str(key), Counter())[type(value).__name__] += 1
    return {
        "encoding": encoding,
        "parseable_object_records": len(records),
        "field_frequency": dict(sorted(key_counts.items())[:100]),
        "field_value_types": {
            key: dict(sorted(counts.items()))
            for key, counts in sorted(type_counts.items())[:100]
        },
    }


def _profile_member(name: str, raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig", errors="replace")
    kind = _kind(name)
    result: dict[str, Any] = {
        "member": name,
        "kind": kind,
        "sample_bytes": len(raw),
        "sample_sha256": hashlib.sha256(raw).hexdigest(),
        "truncated": len(raw) >= MAX_BYTES_PER_MEMBER,
        "line_count_sample": len(text.splitlines()),
        "timestamp_signatures": {
            label: len(pattern.findall(text))
            for label, pattern in TIMESTAMP_PATTERNS.items()
        },
        "content_signatures": {
            label: len(pattern.findall(text))
            for label, pattern in SIGNATURES.items()
        },
    }
    if kind == "json":
        result["structure"] = _json_profile(text)
    elif kind in {"csv", "tsv"}:
        delimiter = "," if kind == "csv" else "\\t"
        try:
            rows = csv.reader(io.StringIO(text), delimiter=delimiter)
            result["header_fields"] = next(rows, [])[:100]
            result["sample_data_rows"] = max(0, sum(1 for _ in rows))
        except csv.Error:
            result["parse_error"] = "csv_reader_error"
    elif kind == "xml":
        try:
            root = ET.fromstring(text)
            tags = Counter(element.tag.split("}")[-1] for element in root.iter())
            result["xml_root"] = root.tag.split("}")[-1]
            result["xml_tag_frequency"] = dict(sorted(tags.items())[:100])
        except ET.ParseError:
            result["parse_error"] = "xml_parse_error_or_truncated_sample"
    return result


def profile_archive(archive_path: str | Path) -> dict[str, Any]:
    path = Path(archive_path)
    if not path.is_file() or not zipfile.is_zipfile(path):
        raise ValueError("archive must be an existing ZIP file")
    with zipfile.ZipFile(path) as archive:
        candidates = [
            info for info in archive.infolist()
            if not info.is_dir()
            and Path(info.filename).suffix.lower() in TEXT_SUFFIXES
            and info.file_size > 0
            and info.file_size <= 16 * 1024 * 1024
        ]
        candidates.sort(key=lambda info: (
            0 if "/logs/" in info.filename.lower() else 1,
            0 if any(token in info.filename.lower() for token in (
                "eve.json", "auth.log", "syslog", "audit", "suricata",
                "zeek", "wazuh", "attackmate", "journal",
            )) else 1,
            info.filename.lower(),
        ))
        selected = candidates[:MAX_MEMBERS_TO_PROFILE]
        profiles = []
        total_read = 0
        for info in selected:
            remaining = MAX_TOTAL_BYTES - total_read
            if remaining <= 0:
                break
            limit = min(MAX_BYTES_PER_MEMBER, remaining)
            with archive.open(info) as stream:
                raw = stream.read(limit)
            total_read += len(raw)
            profiles.append(_profile_member(info.filename, raw))
        return {
            "profile_version": "cam-lds-profile-0.1.0",
            "source_archive": path.name,
            "candidate_text_member_count": len(candidates),
            "profiled_member_count": len(profiles),
            "profiled_bytes": total_read,
            "profile_byte_limit": MAX_TOTAL_BYTES,
            "members": profiles,
            "privacy_boundary": (
                "Metadata only: no raw log lines, payloads, usernames, IP addresses, "
                "command arguments or message values are written to this report."
            ),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = profile_archive(args.archive)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "profile_completed",
        "source_archive": report["source_archive"],
        "candidate_text_member_count": report["candidate_text_member_count"],
        "profiled_member_count": report["profiled_member_count"],
        "profiled_bytes": report["profiled_bytes"],
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
