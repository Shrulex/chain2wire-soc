"""Rights- and checksum-gated TQH-C2 feature/label preflight.

Downloads only the small published feature/label archives (not the 39.9 GB PCAP
release), validates publisher MD5s, records SHA-256, and inspects Parquet/JSONL
schemas without persisting endpoint identifiers or payload data.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import socket
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

RECORD = "https://zenodo.org/records/23905375"
FILES = {
    "TQH-C2_features_v110.zip": "982e1a283d676b952431360d940b3b97",
    "TQH-C2_features_D.zip": "f1f9c3c3cc150570c26cfb6c5ca5d492",
    "TQH-C2_labels_v110.zip": "91e2dd22d97b83ee48b18380f7c843c6",
    "TQH-C2_labels_D.zip": "de944c5ac9bde10e93719c505eadb59f",
}
EXPECTED_LICENSE = "CC BY 4.0"


def digest(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def download_verified(name: str, expected_md5: str, directory: Path) -> dict[str, Any]:
    # Prefer the public record download URL; fall back to the documented
    # InvenioRDM file-content endpoint if the record route is temporarily
    # unavailable. Both paths are pinned to the same immutable record/file.
    url_sources = [
        (f"{RECORD}/files/{name}?download=1", "23905375"),
        (f"https://zenodo.org/api/records/23905375/files/{name}/content", "23905375"),
        (f"https://zenodo.org/records/23905375/files/{name}", "23905375"),
        # Zenodo v1.2.2 record is an immutable earlier version. Its four
        # feature/label archives have the same publisher MD5s as v1.2.5;
        # promotion is still conditional on the exact expected MD5.
        (f"https://zenodo.org/records/22732327/files/{name}?download=1", "22732327"),
        (f"https://zenodo.org/api/records/22732327/files/{name}/content", "22732327"),
        (f"https://zenodo.org/records/22732327/files/{name}", "22732327"),
    ]
    target = directory / name
    partial = target.with_name(target.name + ".part")
    retryable_http_statuses = {408, 425, 429, 500, 502, 503, 504}
    last_error: Exception | None = None

    for url, source_record_id in url_sources:
        request = urllib.request.Request(
            url, headers={"User-Agent": "Chain2Wire-SOC-research-preflight/1.0"}
        )
        for attempt in range(1, 4):
            partial.unlink(missing_ok=True)
            try:
                with urllib.request.urlopen(request, timeout=90) as response, partial.open("wb") as output:
                    while True:
                        block = response.read(1024 * 1024)
                        if not block:
                            break
                        output.write(block)

                actual_md5 = digest(partial, "md5")
                if actual_md5 != expected_md5:
                    partial.unlink(missing_ok=True)
                    raise RuntimeError(f"publisher MD5 mismatch for {name}: {actual_md5}")
                partial.replace(target)
                return {
                    "name": name, "url": url, "download_source_record_id": source_record_id, "size_bytes": target.stat().st_size,
                    "publisher_md5_expected": expected_md5, "publisher_md5_actual": actual_md5,
                    "sha256": digest(target, "sha256"),
                }
            except urllib.error.HTTPError as exc:
                partial.unlink(missing_ok=True)
                last_error = exc
                if exc.code in retryable_http_statuses and attempt < 3:
                    time.sleep(2 ** (attempt - 1))
                    continue
                # A missing route or exhausted transient errors may use the
                # alternate endpoint; permanent auth/policy errors may not.
                if exc.code == 404 or exc.code in retryable_http_statuses:
                    break
                raise
            except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError, http.client.IncompleteRead) as exc:
                partial.unlink(missing_ok=True)
                last_error = exc
                if attempt == 3:
                    break
                time.sleep(2 ** (attempt - 1))

    if last_error is not None:
        raise last_error
    raise RuntimeError(f"download attempts exhausted for {name}")


def safe_zip_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    members = archive.infolist()
    for member in members:
        path = Path(member.filename)
        if path.is_absolute() or ".." in path.parts:
            raise RuntimeError(f"unsafe archive path: {member.filename}")
        if member.file_size > 512 * 1024 * 1024:
            raise RuntimeError(f"oversized archive member: {member.filename}")
    return members


def inspect_archives(directory: Path) -> dict[str, Any]:
    import pyarrow.parquet as pq

    summaries: dict[str, Any] = {}
    for archive_path in sorted(directory.glob("*.zip")):
        with zipfile.ZipFile(archive_path) as archive:
            members = safe_zip_members(archive)
            extracted = directory / archive_path.stem
            extracted.mkdir()
            archive.extractall(extracted)
            parquet_files = sorted(extracted.rglob("*.parquet"))
            jsonl_files = sorted(extracted.rglob("*.jsonl"))
            entry = {
                "archive": archive_path.name,
                "member_count": len(members),
                "parquet_files": [],
                "jsonl_files": [],
            }
            for parquet_path in parquet_files:
                parquet = pq.ParquetFile(parquet_path)
                columns = parquet.schema.names
                metadata = parquet.metadata
                selected = [
                    name for name in (
                        "label_raw", "y", "profile", "encryption_profile",
                        "interval_s", "jitter_pct", "capture_id",
                    ) if name in columns
                ]
                table = pq.read_table(parquet_path, columns=selected)
                aggregates: dict[str, dict[str, int]] = {}
                for field in selected:
                    if field in {"label_raw", "y", "profile", "encryption_profile", "interval_s", "jitter_pct"}:
                        counts: dict[str, int] = {}
                        for value in table[field].to_pylist():
                            label = str(value)
                            counts[label] = counts.get(label, 0) + 1
                        aggregates[field] = dict(sorted(counts.items()))
                capture_ids = table["capture_id"].to_pylist() if "capture_id" in selected else []
                entry["parquet_files"].append({
                    "relative_path": str(parquet_path.relative_to(extracted)),
                    "rows": metadata.num_rows,
                    "row_groups": metadata.num_row_groups,
                    "columns": columns,
                    "aggregate_value_counts": aggregates,
                    "unique_capture_count": len(set(capture_ids)),
                })
            for jsonl_path in jsonl_files:
                rows = 0
                label_counts: dict[str, int] = {}
                field_names: set[str] = set()
                with jsonl_path.open("r", encoding="utf-8") as stream:
                    for line in stream:
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        if not isinstance(record, dict):
                            continue
                        rows += 1
                        field_names.update(record.keys())
                        for key in ("label", "attack", "classification", "verdict", "type"):
                            value = record.get(key)
                            if value is not None and isinstance(value, (str, int, bool)):
                                label = f"{key}={value}"
                                label_counts[label] = label_counts.get(label, 0) + 1
                entry["jsonl_files"].append({
                    "relative_path": str(jsonl_path.relative_to(extracted)),
                    "rows": rows,
                    "fields": sorted(field_names),
                    "label_value_counts": dict(sorted(label_counts.items())),
                })
            summaries[archive_path.name] = entry
    return summaries


def main() -> None:
    try:
        import pyarrow  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("pyarrow is required; install the pinned CI preflight dependency") from exc

    output = Path(os.getenv("TQH_PREFLIGHT_OUTPUT", "artifacts/tqh-c2-preflight"))
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tqh-c2-") as temporary:
        root = Path(temporary)
        downloaded = [
            download_verified(name, md5, root)
            for name, md5 in FILES.items()
        ]
        schema = inspect_archives(root)
    report = {
        "experiment_id": "tqh-c2-public-feature-label-preflight-v1",
        "dataset": {
            "name": "TQH-C2",
            "record": RECORD,
            "version": "1.2.5",
            "doi": "10.5281/zenodo.23905375",
            "byte_identical_fallback_record": "10.5281/zenodo.22732327 (v1.2.2; archive MD5s must match the v1.2.5 manifest)",
            "license": EXPECTED_LICENSE,
            "scope": "feature/label archives only; no PCAP download",
            "published_description": "152,765 per-flow labels across 48 cells with concurrent benign background; four encryption profiles",
        },
        "downloads": downloaded,
        "archive_schema": schema,
        "limitations": [
            "The dataset is controlled testbed traffic, not enterprise SOC telemetry.",
            "Flow-level C2 labels are not human-adjudicated incident dispositions.",
            "Cell/testbed split and label provenance must be audited before training or tuning.",
            "Concurrent benign background labels are not automatically representative of all benign production traffic.",
        ],
    }
    path = output / "preflight.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
