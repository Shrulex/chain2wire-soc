#!/usr/bin/env python3
"""Non-executing archive metadata inspection for a bounded artifact from stdin."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys
import tarfile
import zipfile
from pathlib import PurePosixPath, PureWindowsPath

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 1000
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
MAX_FINDINGS = 200


def _safe_name(name: str) -> bool:
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        return False
    posix = PurePosixPath(name)
    windows = PureWindowsPath(name)
    return (
        not posix.is_absolute()
        and not windows.is_absolute()
        and not windows.drive
        and all(part not in {"..", ""} for part in posix.parts)
        and not name.startswith("/")
    )


def _report(raw: bytes) -> dict:
    digest = hashlib.sha256(raw).hexdigest()
    findings: list[dict] = []
    entries_seen = 0
    expanded = 0
    archive_type = "opaque"

    def finding(code: str, name: str = "", severity: str = "warning") -> None:
        if len(findings) < MAX_FINDINGS:
            findings.append({"code": code, "name": name[:240], "severity": severity})

    if raw.startswith(b"PK\x03\x04") or raw.startswith(b"PK\x05\x06") or raw.startswith(b"PK\x07\x08"):
        archive_type = "zip"
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as archive:
                infos = archive.infolist()
                if len(infos) > MAX_ENTRIES:
                    finding("too_many_archive_entries", severity="high")
                for info in infos[:MAX_ENTRIES]:
                    entries_seen += 1
                    name = info.filename
                    if not _safe_name(name):
                        finding("unsafe_archive_path", name, "high")
                    if info.flag_bits & 0x1:
                        finding("encrypted_archive_entry", name)
                    mode = (info.external_attr >> 16) & 0xFFFF
                    if mode and (mode & 0o170000) == 0o120000:
                        finding("symlink_archive_entry", name, "high")
                    if mode and (mode & 0o170000) not in {0, 0o040000, 0o100000, 0o120000}:
                        finding("special_file_archive_entry", name, "high")
                    if info.file_size < 0 or info.compress_size < 0:
                        finding("invalid_archive_size", name, "high")
                        continue
                    expanded += info.file_size
                    if info.file_size > 0 and info.compress_size == 0:
                        finding("zero_compressed_size", name, "high")
                    elif info.compress_size > 0 and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                        finding("extreme_compression_ratio", name, "high")
                if len(infos) > MAX_ENTRIES:
                    finding("archive_entry_scan_truncated", severity="high")
        except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
            finding("malformed_zip_archive", severity="high")
    elif len(raw) > 262 and raw[257:262] == b"ustar":
        archive_type = "tar"
        try:
            count = 0
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:*") as archive:
                for item in archive:
                    count += 1
                    if count > MAX_ENTRIES:
                        finding("too_many_archive_entries", severity="high")
                        break
                    entries_seen += 1
                    name = item.name
                    if not _safe_name(name):
                        finding("unsafe_archive_path", name, "high")
                    if item.issym() or item.islnk():
                        finding("link_archive_entry", name, "high")
                    if not (item.isfile() or item.isdir() or item.issym() or item.islnk()):
                        finding("special_file_archive_entry", name, "high")
                    if item.size < 0:
                        finding("invalid_archive_size", name, "high")
                    elif item.isfile():
                        expanded += item.size
        except (tarfile.TarError, OSError, ValueError):
            finding("malformed_tar_archive", severity="high")

    if archive_type == "opaque":
        finding("unsupported_non_archive_format", severity="warning")
    if expanded > MAX_EXPANDED_BYTES:
        finding("expanded_size_limit_exceeded", severity="high")
    if entries_seen > MAX_ENTRIES:
        finding("archive_entry_limit_exceeded", severity="high")
    blocked = any(item["severity"] == "high" for item in findings)
    return {
        "scanner_version": "metadata-inspector-0.1.0",
        "status": "requires_review" if findings else "metadata_clean",
        "archive_type": archive_type,
        "sha256": digest,
        "input_bytes": len(raw),
        "entries_seen": entries_seen,
        "expanded_bytes_declared": expanded,
        "findings": findings,
        "finding_count": len(findings),
        "blocked": blocked,
        "execution_performed": False,
        "extraction_performed": False,
    }


def main() -> int:
    raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        result = {
            "scanner_version": "metadata-inspector-0.1.0",
            "status": "rejected",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "input_bytes": len(raw),
            "findings": [{"code": "input_size_limit_exceeded", "severity": "high"}],
            "blocked": True,
            "execution_performed": False,
            "extraction_performed": False,
        }
        sys.stdout.write(json.dumps(result, sort_keys=True) + "\n")
        return 0
    result = _report(raw)
    sys.stdout.write(json.dumps(result, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
