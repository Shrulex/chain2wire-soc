"""Inventory TAR metadata for a bounded OpTC archive without extracting it.

The tool hashes the archive and reads TAR headers/member metadata only. It
never extracts, executes, decompresses, or parses member contents. It is an
inventory aid, not a dataset-admission or label-validation tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import tarfile
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, BinaryIO

DEFAULT_MAX_ARCHIVE_BYTES = 16 * 1024**3
DEFAULT_MAX_MEMBERS = 50_000
MAX_MEMBER_NAME_CHARS = 4096
MAX_REPORTED_UNSAFE_MEMBERS = 100
MAX_REPORTED_DUPLICATES = 100
HASH_CHUNK_BYTES = 1024 * 1024
JSONL_SUFFIXES = (".jsonl", ".ndjson", ".jsonl.gz", ".ndjson.gz")


def _sha256_stream(stream: BinaryIO) -> str:
    digest = hashlib.sha256()
    stream.seek(0)
    for chunk in iter(lambda: stream.read(HASH_CHUNK_BYTES), b""):
        digest.update(chunk)
    stream.seek(0)
    return digest.hexdigest()


def _unsafe_path_reason(name: str) -> str | None:
    if not name:
        return "empty_name"
    if "\x00" in name:
        return "nul_byte"
    if len(name) > MAX_MEMBER_NAME_CHARS:
        return "name_too_long"
    if name.startswith(("/", "\\")):
        return "absolute_path"
    # Treat backslash as a separator too: a Windows extractor may interpret
    # it even though POSIX TAR readers normally do not.
    normalized = name.replace("\\", "/")
    posix = PurePosixPath(normalized)
    windows = PureWindowsPath(name)
    if posix.is_absolute() or windows.is_absolute() or windows.drive:
        return "absolute_or_drive_path"
    if any(part == ".." for part in normalized.split("/")):
        return "parent_traversal"
    return None


def _member_kind(member: tarfile.TarInfo) -> str:
    if member.isfile():
        return "regular_file"
    if member.isdir():
        return "directory"
    if member.issym():
        return "symlink"
    if member.islnk():
        return "hardlink"
    if member.isfifo():
        return "fifo"
    if member.ischr():
        return "character_device"
    if member.isblk():
        return "block_device"
    return "other"


def _jsonl_candidate(name: str, kind: str, unsafe_path: bool) -> bool:
    lowered = name.casefold()
    return (
        kind == "regular_file"
        and not unsafe_path
        and lowered.endswith(JSONL_SUFFIXES)
    )


def _require_positive(value: int, label: str) -> None:
    if isinstance(value, bool) or value < 1:
        raise ValueError(f"{label} must be a positive integer")


def inventory_archive(
    archive_path: str | Path,
    *,
    max_archive_bytes: int = DEFAULT_MAX_ARCHIVE_BYTES,
    max_members: int = DEFAULT_MAX_MEMBERS,
) -> dict[str, Any]:
    """Return bounded TAR header metadata; no member payload is extracted/read."""
    _require_positive(max_archive_bytes, "max_archive_bytes")
    _require_positive(max_members, "max_members")

    path = Path(archive_path)
    if path.is_symlink():
        raise ValueError("archive path must not be a symbolic link")
    if not path.is_file():
        raise FileNotFoundError(f"archive does not exist or is not a regular file: {path}")

    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("archive input must be a regular file")
        if before.st_size > max_archive_bytes:
            raise ValueError(
                f"archive size {before.st_size} exceeds max_archive_bytes={max_archive_bytes}; "
                "do not raise the limit until storage and review capacity are confirmed"
            )

        archive_sha256 = _sha256_stream(stream)
        members: list[dict[str, Any]] = []
        member_types: Counter[str] = Counter()
        seen_names: set[str] = set()
        duplicate_names: list[str] = []
        duplicate_occurrences = 0
        unsafe_members: list[dict[str, str]] = []
        regular_file_bytes = 0
        jsonl_candidates = 0
        unsafe_member_count = 0
        unsafe_link_count = 0
        member_limit_reached = False

        try:
            # r: is deliberately uncompressed TAR only. It seeks over payload
            # regions to find subsequent headers; no extractfile() call is made.
            with tarfile.open(fileobj=stream, mode="r:", encoding="utf-8", errors="surrogateescape") as archive:
                while True:
                    if len(members) >= max_members:
                        # A one-header look-ahead distinguishes exact-limit
                        # archives from archives truncated by the member cap.
                        extra = archive.next()
                        member_limit_reached = extra is not None
                        break
                    member = archive.next()
                    if member is None:
                        break

                    kind = _member_kind(member)
                    name = member.name
                    path_reason = _unsafe_path_reason(name)
                    link_reason = None
                    linkname = member.linkname if kind in {"symlink", "hardlink"} else ""
                    if linkname:
                        link_reason = _unsafe_path_reason(linkname)
                        if link_reason:
                            unsafe_link_count += 1
                    unsafe_path = path_reason is not None or link_reason is not None
                    if unsafe_path:
                        unsafe_member_count += 1
                        if len(unsafe_members) < MAX_REPORTED_UNSAFE_MEMBERS:
                            unsafe_members.append({
                                "name": name[:MAX_MEMBER_NAME_CHARS],
                                "path_reason": path_reason or "",
                                "link_reason": link_reason or "",
                            })

                    # Case-folded normalized names catch duplicate/case-collision
                    # entries that can overwrite one another on common filesystems.
                    collision_key = name.replace("\\", "/").rstrip("/").casefold()
                    if collision_key in seen_names:
                        duplicate_occurrences += 1
                        if len(duplicate_names) < MAX_REPORTED_DUPLICATES:
                            duplicate_names.append(name[:MAX_MEMBER_NAME_CHARS])
                    seen_names.add(collision_key)

                    is_candidate = _jsonl_candidate(name, kind, unsafe_path)
                    if is_candidate:
                        jsonl_candidates += 1
                    if kind == "regular_file":
                        regular_file_bytes += max(0, member.size)
                    member_types[kind] += 1
                    members.append({
                        "name": name[:MAX_MEMBER_NAME_CHARS],
                        "name_truncated": len(name) > MAX_MEMBER_NAME_CHARS,
                        "kind": kind,
                        "size_bytes": max(0, member.size),
                        "unsafe_path": unsafe_path,
                        "path_reason": path_reason or None,
                        "linkname": linkname[:MAX_MEMBER_NAME_CHARS] if linkname else None,
                        "unsafe_link_target": link_reason is not None,
                        "jsonl_candidate_by_name_only": is_candidate,
                    })
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise ValueError(f"could not inventory TAR headers: {type(exc).__name__}: {exc}") from exc

        after = os.fstat(stream.fileno())
        if (
            before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ino != after.st_ino
        ):
            raise RuntimeError("archive changed while it was being inventoried; discard this report and retry")

    complete = not member_limit_reached
    warnings: list[str] = []
    if member_limit_reached:
        warnings.append(
            f"inventory stopped at max_members={max_members}; the report is incomplete"
        )
    if unsafe_member_count:
        warnings.append(
            f"{unsafe_member_count} member path(s) or link target(s) require manual review; nothing was extracted"
        )
    if duplicate_occurrences:
        warnings.append(
            f"{duplicate_occurrences} duplicate or case-colliding member name occurrence(s) were found"
        )

    return {
        "profile_type": "optc_tar_metadata_inventory_only",
        "source_archive": {
            "filename": path.name,
            "bytes": before.st_size,
            "sha256": archive_sha256,
            "format": "uncompressed_tar",
        },
        "inventory_complete": complete,
        "member_limit_reached": member_limit_reached,
        "members_profiled": len(members),
        "summary": {
            "member_types": dict(member_types),
            "regular_file_bytes_declared": regular_file_bytes,
            "jsonl_candidate_members_by_filename_only": jsonl_candidates,
            "unsafe_member_count": unsafe_member_count,
            "unsafe_link_target_count": unsafe_link_count,
            "duplicate_or_case_collision_occurrences": duplicate_occurrences,
            "unsafe_member_examples": unsafe_members,
            "duplicate_member_examples": duplicate_names,
        },
        "members": members,
        "limits": {
            "max_archive_bytes": max_archive_bytes,
            "max_members": max_members,
            "max_member_name_chars": MAX_MEMBER_NAME_CHARS,
            "supported_archive_format": "uncompressed TAR only",
            "jsonl_candidate_suffixes": list(JSONL_SUFFIXES),
        },
        "archive_bytes_hashed": True,
        "member_payloads_interpreted": False,
        "member_contents_parsed": False,
        "extraction_performed": False,
        "execution_performed": False,
        "labels_assigned": False,
        "semantic_joins_validated": False,
        "warnings": warnings,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inventory bounded uncompressed TAR metadata; never extracts or reads member payloads."
    )
    parser.add_argument("archive", help="path to a local uncompressed .tar archive")
    parser.add_argument(
        "--max-archive-bytes",
        type=int,
        default=DEFAULT_MAX_ARCHIVE_BYTES,
        help=f"reject archives larger than this before reading (default: {DEFAULT_MAX_ARCHIVE_BYTES})",
    )
    parser.add_argument(
        "--max-members",
        type=int,
        default=DEFAULT_MAX_MEMBERS,
        help=f"maximum TAR members to inventory (default: {DEFAULT_MAX_MEMBERS})",
    )
    parser.add_argument("--output", default="-", help="JSON report path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report = inventory_archive(
            args.archive,
            max_archive_bytes=args.max_archive_bytes,
            max_members=args.max_members,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"OpTC TAR inventory failed: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if args.output == "-":
        print(rendered, end="")
        return 0

    output = Path(args.output)
    source = Path(args.archive)
    if output.resolve() == source.resolve():
        print("OpTC TAR inventory failed: report path must not overwrite the source archive", file=sys.stderr)
        return 2
    if output.is_symlink():
        print("OpTC TAR inventory failed: report path must not be a symbolic link", file=sys.stderr)
        return 2
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    except OSError as exc:
        print(f"OpTC TAR inventory failed while writing the report: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
