"""Bounded, in-memory reader for untrusted npm tarballs.

The reader never extracts members to disk, follows links, imports modules, or
executes package scripts. It keeps only package.json and JS/TS source files.
"""

from __future__ import annotations

import gzip
import io
import tarfile
import zlib
from collections import Counter
from dataclasses import dataclass
from pathlib import PurePosixPath

MAX_ARCHIVE_BYTES = 10 * 1024 * 1024
MAX_EXPANDED_TAR_BYTES = 32 * 1024 * 1024
MAX_DECLARED_MEMBER_BYTES = 24 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 1_000
MAX_SOURCE_FILES = 50
MAX_SOURCE_FILE_BYTES = 1_000_000
MAX_TOTAL_SOURCE_BYTES = 4 * 1024 * 1024

_SOURCE_SUFFIXES = {".js", ".jsx", ".cjs", ".mjs", ".ts", ".tsx"}


class ArchiveLimitError(ValueError):
    """Raised when a compressed, expanded, member, or source limit is exceeded."""


@dataclass(frozen=True, slots=True)
class NpmArchiveContents:
    files: tuple[tuple[str, bytes], ...]
    members_seen: int
    expanded_tar_bytes: int
    skipped_members: int
    skipped_reasons: dict[str, int]
    compressed_bytes: int


class _LimitedReader:
    """Count bytes produced by gzip so tar metadata/data decompression is bounded."""

    def __init__(self, source: gzip.GzipFile, limit: int) -> None:
        self._source = source
        self._limit = limit
        self.bytes_read = 0

    def read(self, size: int = -1) -> bytes:
        remaining = self._limit - self.bytes_read
        request_size = remaining + 1 if size < 0 else min(size, remaining + 1)
        data = self._source.read(request_size)
        self.bytes_read += len(data)
        if self.bytes_read > self._limit:
            raise ArchiveLimitError("expanded tar stream exceeds the 32 MiB safety limit")
        return data


def _safe_member_path(name: str) -> str | None:
    """Return a normalized relative POSIX path, or None for unsafe paths."""
    if (
        not name
        or name != name.strip()
        or name.startswith(("/", "\\"))
        or "\\" in name
        or "\x00" in name
        or ":" in name.split("/", 1)[0]
    ):
        return None
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return None
    return "/".join(parts)


def _is_source_or_manifest(path: str) -> bool:
    candidate = PurePosixPath(path)
    return candidate.name == "package.json" or candidate.suffix.lower() in _SOURCE_SUFFIXES


def read_npm_package_archive(data: bytes) -> NpmArchiveContents:
    """Read a small npm .tgz in memory and return only validated package source files."""
    compressed_bytes = len(data)
    if not data:
        raise ValueError("npm package archive is empty")
    if compressed_bytes > MAX_ARCHIVE_BYTES:
        raise ArchiveLimitError("compressed npm archive exceeds the 10 MiB safety limit")

    selected: dict[str, bytes] = {}
    skipped: Counter[str] = Counter()
    members_seen = 0
    declared_member_bytes = 0

    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data), mode="rb") as gzip_stream:
            bounded_stream = _LimitedReader(gzip_stream, MAX_EXPANDED_TAR_BYTES)
            with tarfile.open(fileobj=bounded_stream, mode="r|") as archive:
                while True:
                    member = archive.next()
                    if member is None:
                        break
                    members_seen += 1
                    if members_seen > MAX_ARCHIVE_MEMBERS:
                        raise ArchiveLimitError(
                            f"npm archive contains more than {MAX_ARCHIVE_MEMBERS} members"
                        )

                    if not member.isfile():
                        skipped["non_regular_member"] += 1
                        continue

                    if member.size < 0:
                        raise ValueError("npm archive contains a negative member size")
                    declared_member_bytes += member.size
                    if declared_member_bytes > MAX_DECLARED_MEMBER_BYTES:
                        raise ArchiveLimitError(
                            "declared regular-file content exceeds the 24 MiB archive limit"
                        )

                    member_path = _safe_member_path(member.name)
                    if member_path is None:
                        skipped["unsafe_path"] += 1
                        continue
                    if not _is_source_or_manifest(member_path):
                        skipped["unsupported_file_type"] += 1
                        continue
                    if member.size > MAX_SOURCE_FILE_BYTES:
                        skipped["source_file_over_1_mib"] += 1
                        continue
                    if member_path in selected:
                        raise ValueError("npm archive contains duplicate source paths")
                    if len(selected) >= MAX_SOURCE_FILES:
                        raise ArchiveLimitError(
                            f"npm archive contains more than {MAX_SOURCE_FILES} candidate source files"
                        )

                    source = archive.extractfile(member)
                    if source is None:
                        skipped["member_data_unavailable"] += 1
                        continue
                    content = source.read(MAX_SOURCE_FILE_BYTES + 1)
                    if len(content) != member.size:
                        raise ValueError("npm archive contains a truncated source member")
                    if len(content) > MAX_SOURCE_FILE_BYTES:
                        raise ArchiveLimitError("source file exceeds the 1 MiB limit")
                    selected[member_path] = content

            # tarfile's streaming reader may stop after end-of-archive blocks
            # without consuming the gzip footer. Drain the bounded decompressor
            # so gzip CRC/ISIZE verification runs before the archive is accepted.
            bytes_before_drain = bounded_stream.bytes_read
            drained_bytes = 0
            while chunk := bounded_stream.read(64 * 1024):
                drained_bytes += len(chunk)
            expanded_bytes = bounded_stream.bytes_read
            if expanded_bytes - bytes_before_drain != drained_bytes:
                raise RuntimeError("bounded gzip footer drain did not account for all emitted bytes")
    except ArchiveLimitError:
        raise
    except (gzip.BadGzipFile, EOFError, OSError, tarfile.TarError, zlib.error) as exc:
        raise ValueError(f"npm archive is not a valid readable gzip tar: {type(exc).__name__}") from exc

    manifests = [path for path in selected if PurePosixPath(path).name == "package.json"]
    if not manifests:
        raise ValueError("npm archive contains no package.json")
    shallowest_depth = min(path.count("/") for path in manifests)
    roots = [path for path in manifests if path.count("/") == shallowest_depth]
    if len(roots) != 1:
        raise ValueError("npm archive must contain exactly one shallowest package.json")

    manifest_path = roots[0]
    root_dir = str(PurePosixPath(manifest_path).parent)
    root_prefix = "" if root_dir == "." else root_dir + "/"
    package_files: list[tuple[str, bytes]] = []
    for path, content in selected.items():
        if root_prefix:
            if not path.startswith(root_prefix):
                skipped["outside_package_root"] += 1
                continue
            relative_path = path[len(root_prefix) :]
        else:
            relative_path = path
        if relative_path == "package.json" or (PurePosixPath(relative_path).name != "package.json" and PurePosixPath(relative_path).suffix.lower() in _SOURCE_SUFFIXES):
            package_files.append((relative_path, content))
        else:
            skipped["outside_supported_package_source"] += 1

    if not any(path == "package.json" for path, _ in package_files):
        raise ValueError("npm archive root manifest could not be resolved")
    if len(package_files) > MAX_SOURCE_FILES:
        raise ArchiveLimitError("package root contains more than 50 source files")

    total_source_bytes = sum(len(content) for _, content in package_files)
    if total_source_bytes > MAX_TOTAL_SOURCE_BYTES:
        raise ArchiveLimitError("package source files exceed the 4 MiB aggregate limit")

    package_files.sort(key=lambda item: item[0])
    return NpmArchiveContents(
        files=tuple(package_files),
        members_seen=members_seen,
        expanded_tar_bytes=expanded_bytes,
        skipped_members=sum(skipped.values()),
        skipped_reasons=dict(sorted(skipped.items())),
        compressed_bytes=compressed_bytes,
    )
