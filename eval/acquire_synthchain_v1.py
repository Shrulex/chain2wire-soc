"""Acquire and inspect the pinned SynthChain v1 archive without extracting or executing it.

The utility verifies the Zenodo record metadata, publisher MD5, computes SHA-256,
and emits a bounded per-member inventory. It never extracts archive paths.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import PurePosixPath
from typing import Any

RECORD_API = "https://zenodo.org/api/records/18481572"
EXPECTED_NAME = "SynthChain.zip"
EXPECTED_MD5 = "9a5c32306d6ef596d4d08511ed79fcf8"
MAX_ARCHIVE_BYTES = 100_000_000
MAX_MEMBERS = 20_000
MAX_UNCOMPRESSED_BYTES = 2_000_000_000
CHUNK = 1024 * 1024


class AdmissionError(RuntimeError):
    pass


def _read_url(url: str, *, max_bytes: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Chain2Wire-SOC-research-audit/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise AdmissionError(f"response exceeds bounded size ({max_bytes} bytes)")
    return data


def _safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and not re.match(r"^[A-Za-z]:", name)


def acquire_and_inventory() -> dict[str, Any]:
    metadata = json.loads(_read_url(RECORD_API, max_bytes=2_000_000))
    files_section = metadata.get("files", [])
    files = files_section.get("entries", []) if isinstance(files_section, dict) else files_section
    matches = [item for item in files if isinstance(item, dict) and item.get("key") == EXPECTED_NAME]
    if len(matches) != 1:
        raise AdmissionError(f"expected exactly one {EXPECTED_NAME} in pinned Zenodo record")
    item = matches[0]
    size = int(item.get("size", -1))
    checksum = str(item.get("checksum", ""))
    if size <= 0 or size > MAX_ARCHIVE_BYTES:
        raise AdmissionError(f"archive size outside configured bound: {size}")
    if checksum.lower() not in {f"md5:{EXPECTED_MD5}", EXPECTED_MD5}:
        raise AdmissionError(f"publisher MD5 differs from pinned v1 metadata: {checksum}")
    links = item.get("links", {})
    download_url = links.get("self") or links.get("download")
    if not download_url:
        raise AdmissionError("Zenodo metadata did not provide a file download URL")
    archive = _read_url(download_url, max_bytes=MAX_ARCHIVE_BYTES)
    if len(archive) != size:
        raise AdmissionError(f"downloaded size mismatch: expected {size}, got {len(archive)}")
    md5 = hashlib.md5(archive, usedforsecurity=False).hexdigest()
    if md5 != EXPECTED_MD5:
        raise AdmissionError(f"publisher MD5 verification failed: {md5}")
    sha256 = hashlib.sha256(archive).hexdigest()

    members: list[dict[str, Any]] = []
    text_summaries: list[dict[str, Any]] = []
    case_evidence_summaries: list[dict[str, Any]] = []
    total_uncompressed = 0
    with zipfile.ZipFile(__import__("io").BytesIO(archive)) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_MEMBERS:
            raise AdmissionError(f"archive member count exceeds {MAX_MEMBERS}")
        seen: set[str] = set()
        for info in infos:
            if info.filename in seen:
                raise AdmissionError(f"duplicate archive member name: {info.filename}")
            seen.add(info.filename)
            if not _safe_member(info.filename):
                raise AdmissionError(f"unsafe archive member path: {info.filename}")
            if info.flag_bits & 0x1:
                raise AdmissionError(f"encrypted archive member not supported: {info.filename}")
            if info.is_dir():
                members.append({"path": info.filename, "directory": True, "size": 0})
                continue
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                raise AdmissionError("archive total uncompressed size exceeds configured bound")
            if info.file_size and info.compress_size == 0:
                raise AdmissionError(f"invalid compressed size for {info.filename}")
            if info.compress_size and info.file_size / info.compress_size > 500:
                raise AdmissionError(f"suspicious compression ratio for {info.filename}")
            digest = hashlib.sha256()
            actual = 0
            with zf.open(info, "r") as member:
                while True:
                    chunk = member.read(CHUNK)
                    if not chunk:
                        break
                    actual += len(chunk)
                    if actual > info.file_size:
                        raise AdmissionError(f"member expanded beyond declared size: {info.filename}")
                    digest.update(chunk)
            if actual != info.file_size:
                raise AdmissionError(f"member size mismatch: {info.filename}")
            members.append({
                "path": info.filename,
                "directory": False,
                "size": actual,
                "compressed_size": info.compress_size,
                "sha256": digest.hexdigest(),
            })
            suffix = PurePosixPath(info.filename).suffix.lower()
            if info.filename.startswith("SynthChain/ana/case_evidence/") and suffix == ".csv":
                with zf.open(info, "r") as member:
                    stream = io.TextIOWrapper(member, encoding="utf-8-sig", errors="replace", newline="")
                    reader = csv.DictReader(stream)
                    columns = reader.fieldnames or []
                    row_count = 0
                    step_counts: dict[str, int] = {}
                    source_counts: dict[str, int] = {}
                    missing_counts = {key: 0 for key in ("ts", "step", "source", "source_file")}
                    timestamp_min: str | None = None
                    timestamp_max: str | None = None
                    for row in reader:
                        row_count += 1
                        for key in missing_counts:
                            if key in columns and not (row.get(key) or "").strip():
                                missing_counts[key] += 1
                        step = (row.get("step") or "").strip()
                        source = (row.get("source") or "").strip()
                        timestamp = (row.get("ts") or "").strip()
                        if step:
                            step_counts[step] = step_counts.get(step, 0) + 1
                        if source:
                            source_counts[source] = source_counts.get(source, 0) + 1
                        if timestamp:
                            timestamp_min = timestamp if timestamp_min is None else min(timestamp_min, timestamp)
                            timestamp_max = timestamp if timestamp_max is None else max(timestamp_max, timestamp)
                    case_evidence_summaries.append({
                        "path": info.filename,
                        "bytes": actual,
                        "columns": columns,
                        "rows": row_count,
                        "step_counts": dict(sorted(step_counts.items())),
                        "source_counts": dict(sorted(source_counts.items())),
                        "missing_counts": missing_counts,
                        "timestamp_min": timestamp_min,
                        "timestamp_max": timestamp_max,
                        "annotation_interpretation": "publisher-provided event-step evidence; not independently re-adjudicated by Chain2Wire",
                    })
            if actual <= 2_000_000 and suffix in {".md", ".txt", ".csv", ".tsv"}:
                with zf.open(info, "r") as member:
                    raw_text = member.read(2_000_001)
                if len(raw_text) <= 2_000_000:
                    decoded = raw_text.decode("utf-8-sig", errors="replace")
                    summary: dict[str, Any] = {"path": info.filename, "kind": suffix[1:]}
                    if suffix == ".md" and PurePosixPath(info.filename).name.lower() == "readme.md":
                        summary["preview"] = decoded[:12_000]
                    elif suffix in {".csv", ".tsv"}:
                        delimiter = "\t" if suffix == ".tsv" else ","
                        reader = csv.DictReader(io.StringIO(decoded), delimiter=delimiter)
                        summary["columns"] = reader.fieldnames or []
                        row_count = 0
                        sample_rows: list[dict[str, str]] = []
                        label_counts: dict[str, dict[str, int]] = {}
                        for row in reader:
                            row_count += 1
                            if info.filename.startswith(("SynthChain/ana/", "SynthChain/scenarios/")) and len(sample_rows) < 5:
                                sample_rows.append({key: (value or "")[:300] for key, value in row.items() if key})
                            for key, value in row.items():
                                if key and value and any(token in key.lower() for token in ("label", "class", "attack", "benign", "ttp", "technique")):
                                    bucket = label_counts.setdefault(key, {})
                                    normalized = value.strip()[:128]
                                    bucket[normalized] = bucket.get(normalized, 0) + 1
                        summary["data_rows"] = row_count
                        if sample_rows:
                            summary["sample_rows"] = sample_rows
                        summary["candidate_label_value_counts"] = label_counts
                    elif suffix == ".txt":
                        summary["preview"] = decoded[:4_000]
                    text_summaries.append(summary)

    return {
        "dataset": "SynthChain",
        "record": "https://zenodo.org/records/18481572",
        "version": "v1",
        "license_record_declaration": "CC BY 4.0",
        "archive": EXPECTED_NAME,
        "archive_size": size,
        "publisher_md5": md5,
        "archive_sha256": sha256,
        "member_count": len(members),
        "uncompressed_bytes": total_uncompressed,
        "members": members,
        "text_summaries": text_summaries,
        "case_evidence_summaries": case_evidence_summaries,
        "admission_decision": "NOT_ADMITTED",
        "reason": "Inventory and integrity checks do not replace human review of per-file rights, schemas, label lineage, reviewer independence and scenario split.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="synthchain-acquisition-manifest.json")
    args = parser.parse_args()
    try:
        report = acquire_and_inventory()
    except (AdmissionError, OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"ACQUISITION_FAILED: {exc}", file=sys.stderr)
        return 2
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({key: value for key, value in report.items() if key != "members"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
