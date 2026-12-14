#!/usr/bin/env python3
"""Bounded, non-executing YARA and archive-metadata inspection from stdin."""
from __future__ import annotations

import hashlib
import io
import json
import tarfile
import time
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 1_000
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
MAX_FINDINGS = 200
MAX_MEMBER_SCAN_BYTES = 4 * 1024 * 1024
MAX_TOTAL_SCAN_BYTES = 16 * 1024 * 1024
MAX_SCAN_FILES = 64
MAX_SCAN_SECONDS = 6.0
YARA_TIMEOUT_SECONDS = 1
MAX_YARA_MATCHES = 100
SCANNER_VERSION = "yara-static-inspector-0.2.0"
RULES_PATH = Path(__file__).with_name("rules") / "chain2wire.yar"
SEVERITIES = {"info", "low", "medium", "high", "critical"}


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


def _load_yara() -> tuple[Any, str, str]:
    import yara

    source = RULES_PATH.read_bytes()
    ruleset_sha256 = hashlib.sha256(source).hexdigest()
    rules = yara.compile(filepath=str(RULES_PATH), includes=False)
    return rules, str(getattr(yara, "__version__", "unknown")), ruleset_sha256


def _report(raw: bytes) -> dict[str, Any]:
    digest = hashlib.sha256(raw).hexdigest()
    findings: list[dict[str, Any]] = []
    matches: list[dict[str, Any]] = []
    entries_seen = expanded = scanned_files = scanned_bytes = 0
    archive_type = "opaque"
    scan_complete = True
    yara_available = False
    yara_version = "unavailable"
    ruleset_sha256: str | None = None
    rules = None
    deadline = time.monotonic() + MAX_SCAN_SECONDS

    def finding(code: str, name: str = "", severity: str = "warning") -> None:
        if len(findings) < MAX_FINDINGS:
            findings.append({"code": code, "name": name[:240], "severity": severity})

    def incomplete(code: str, name: str = "") -> None:
        nonlocal scan_complete
        scan_complete = False
        finding(code, name, "high")

    try:
        rules, yara_version, ruleset_sha256 = _load_yara()
        yara_available = True
    except Exception as exc:
        # Never expose local paths or raw parser diagnostics in telemetry.
        scan_complete = False
        yara_version = type(exc).__name__
        finding("yara_engine_unavailable_or_rules_invalid", severity="high")

    def scan_member(data: bytes, name: str) -> None:
        nonlocal scanned_files, scanned_bytes
        if rules is None:
            return
        if time.monotonic() > deadline:
            incomplete("yara_scan_time_budget_exceeded", name)
            return
        if scanned_files >= MAX_SCAN_FILES:
            incomplete("yara_file_scan_limit_exceeded", name)
            return
        if not data:
            return
        if len(data) > MAX_MEMBER_SCAN_BYTES or scanned_bytes + len(data) > MAX_TOTAL_SCAN_BYTES:
            incomplete("yara_content_budget_exceeded", name)
            return
        try:
            rule_matches = rules.match(data=data, timeout=YARA_TIMEOUT_SECONDS)
        except Exception:
            incomplete("yara_match_failed_or_timed_out", name)
            return
        scanned_files += 1
        scanned_bytes += len(data)
        for item in rule_matches:
            if len(matches) >= MAX_YARA_MATCHES:
                incomplete("yara_match_limit_exceeded", name)
                return
            metadata = item.meta if isinstance(item.meta, dict) else {}
            raw_severity = str(metadata.get("severity", "medium")).lower()
            severity = raw_severity if raw_severity in SEVERITIES else "high"
            test_only = metadata.get("test_only") is True
            if test_only and severity != "info":
                severity = "high"
            matches.append({
                "rule": str(item.rule)[:128],
                "namespace": str(getattr(item, "namespace", "default"))[:64],
                "tags": [str(tag)[:64] for tag in list(item.tags)[:32]],
                "severity": severity,
                "confidence": str(metadata.get("confidence", "unspecified"))[:32],
                "description": str(metadata.get("description", ""))[:240],
                "test_only": test_only,
                "source": name[:240],
            })
            finding("yara_signature_match", str(item.rule), severity)

    if len(raw) > MAX_INPUT_BYTES:
        incomplete("input_size_limit_exceeded")
        return {
            "scanner_version": SCANNER_VERSION, "status": "blocked",
            "archive_type": archive_type, "sha256": digest, "input_bytes": len(raw),
            "entries_seen": 0, "expanded_bytes_declared": 0, "findings": findings,
            "finding_count": len(findings), "yara_engine_available": yara_available,
            "yara_engine_version": yara_version, "yara_ruleset_sha256": ruleset_sha256,
            "yara_scan_complete": False, "yara_scanned_files": 0,
            "yara_scanned_bytes": 0, "yara_matches": [], "blocked": True,
            "execution_performed": False, "extraction_performed": False,
        }

    is_zip = raw.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"))
    is_ustar = len(raw) > 262 and raw[257:262] == b"ustar"
    is_gzip_tar_candidate = raw.startswith(b"\x1f\x8b")

    if is_zip:
        archive_type = "zip"
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as archive:
                infos = archive.infolist()
                if len(infos) > MAX_ENTRIES:
                    incomplete("too_many_archive_entries")
                for info in infos[:MAX_ENTRIES]:
                    entries_seen += 1
                    name = info.filename
                    if not _safe_name(name):
                        finding("unsafe_archive_path", name, "high")
                        scan_complete = False
                        continue
                    if info.is_dir():
                        continue
                    if info.flag_bits & 0x1:
                        incomplete("encrypted_archive_entry", name)
                        continue
                    mode = (info.external_attr >> 16) & 0xFFFF
                    kind = mode & 0o170000
                    if kind == 0o120000:
                        finding("symlink_archive_entry", name, "high")
                        scan_complete = False
                        continue
                    if kind not in {0, 0o100000}:
                        finding("special_file_archive_entry", name, "high")
                        scan_complete = False
                        continue
                    if info.file_size < 0 or info.compress_size < 0:
                        incomplete("invalid_archive_size", name)
                        continue
                    expanded += info.file_size
                    if info.file_size > MAX_EXPANDED_BYTES:
                        incomplete("expanded_size_limit_exceeded", name)
                        continue
                    if info.file_size > 0 and info.compress_size == 0:
                        incomplete("zero_compressed_size", name)
                        continue
                    if info.compress_size > 0 and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                        incomplete("extreme_compression_ratio", name)
                        continue
                    if rules is None:
                        scan_complete = False
                        continue
                    if info.file_size > MAX_MEMBER_SCAN_BYTES:
                        incomplete("yara_member_size_limit_exceeded", name)
                        continue
                    if info.file_size > MAX_TOTAL_SCAN_BYTES - scanned_bytes:
                        incomplete("yara_total_scan_budget_exceeded", name)
                        continue
                    if time.monotonic() > deadline:
                        incomplete("yara_scan_time_budget_exceeded", name)
                        break
                    try:
                        with archive.open(info, "r") as stream:
                            content = stream.read(MAX_MEMBER_SCAN_BYTES + 1)
                    except Exception:
                        incomplete("archive_member_read_failed", name)
                        continue
                    if len(content) != info.file_size or len(content) > MAX_MEMBER_SCAN_BYTES:
                        incomplete("archive_member_size_mismatch", name)
                        continue
                    scan_member(content, name)
                if len(infos) > MAX_ENTRIES:
                    incomplete("archive_entry_scan_truncated")
        except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
            incomplete("malformed_zip_archive")
    elif is_ustar or is_gzip_tar_candidate:
        try:
            # Streaming mode avoids materialising compressed TAR archives or extracting members.
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r|*") as archive:
                archive_type = "tar"
                for item in archive:
                    entries_seen += 1
                    if entries_seen > MAX_ENTRIES:
                        incomplete("too_many_archive_entries")
                        break
                    name = item.name
                    if not _safe_name(name):
                        finding("unsafe_archive_path", name, "high")
                        scan_complete = False
                        break
                    if item.issym() or item.islnk():
                        finding("link_archive_entry", name, "high")
                        scan_complete = False
                        continue
                    if not item.isfile():
                        if not item.isdir():
                            finding("special_file_archive_entry", name, "high")
                            scan_complete = False
                        continue
                    if item.size < 0 or item.size > MAX_EXPANDED_BYTES:
                        incomplete("invalid_or_oversized_tar_member", name)
                        break
                    expanded += item.size
                    if rules is None:
                        scan_complete = False
                        break
                    if item.size > MAX_MEMBER_SCAN_BYTES:
                        incomplete("yara_member_size_limit_exceeded", name)
                        break
                    if item.size > MAX_TOTAL_SCAN_BYTES - scanned_bytes:
                        incomplete("yara_total_scan_budget_exceeded", name)
                        break
                    if time.monotonic() > deadline:
                        incomplete("yara_scan_time_budget_exceeded", name)
                        break
                    stream = archive.extractfile(item)
                    if stream is None:
                        incomplete("archive_member_read_failed", name)
                        continue
                    with stream:
                        content = stream.read(MAX_MEMBER_SCAN_BYTES + 1)
                    if len(content) != item.size or len(content) > MAX_MEMBER_SCAN_BYTES:
                        incomplete("archive_member_size_mismatch", name)
                        continue
                    scan_member(content, name)
        except (tarfile.TarError, OSError, ValueError):
            if archive_type != "tar":
                archive_type = "opaque"
                finding("unsupported_non_archive_format")
                scan_member(raw, "<artifact>")
            else:
                incomplete("malformed_tar_archive")
    else:
        finding("unsupported_non_archive_format")
        scan_member(raw, "<artifact>")

    if expanded > MAX_EXPANDED_BYTES:
        incomplete("expanded_size_limit_exceeded")
    if not yara_available:
        scan_complete = False

    blocked = (
        not yara_available
        or not scan_complete
        or any(item["severity"] in {"high", "critical"} for item in findings)
    )
    status = "blocked" if blocked else ("requires_review" if findings or matches else "no_signature_match")
    return {
        "scanner_version": SCANNER_VERSION,
        "status": status,
        "archive_type": archive_type,
        "sha256": digest,
        "input_bytes": len(raw),
        "entries_seen": entries_seen,
        "expanded_bytes_declared": expanded,
        "findings": findings,
        "finding_count": len(findings),
        "yara_engine_available": yara_available,
        "yara_engine_version": yara_version,
        "yara_ruleset_sha256": ruleset_sha256,
        "yara_scan_complete": scan_complete and yara_available,
        "yara_scanned_files": scanned_files,
        "yara_scanned_bytes": scanned_bytes,
        "yara_matches": matches,
        "blocked": blocked,
        "execution_performed": False,
        "extraction_performed": False,
    }


def main() -> int:
    raw = __import__("sys").stdin.buffer.read(MAX_INPUT_BYTES + 1)
    print(json.dumps(_report(raw), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
