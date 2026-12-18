"""Bounded, line-ground-truth adapter for the synthetic AIT Log Data Set v2.1.

The adapter reads one locally acquired testbed ZIP without extracting it.
Only log files with a mirrored ground-truth file are emitted. Unmatched lines
inside those explicitly paired files are labelled normal exactly as described
by the dataset publisher; unrelated, unpaired logs are never treated as normal.

This is a synthetic testbed integration track. Its output is deliberately not
compatible with eval.real_telemetry and must not be reported as production or
real-world detection accuracy.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, TextIO


DATASET_ID = "ait-log-data-set-v2.1"
DATASET_VERSION = "v2.1"
DATASET_DOI = "10.5281/zenodo.19483937"
DATASET_URL = "https://zenodo.org/records/19483937"
DATASET_LICENSE = "CC-BY-NC-SA-4.0"
DEFAULT_MAX_ARCHIVE_BYTES = 2 * 1024**3
DEFAULT_MAX_MEMBER_BYTES = 4 * 1024**3
DEFAULT_MAX_TOTAL_EXPANDED_BYTES = 40 * 1024**3
DEFAULT_MAX_COMPRESSION_RATIO = 1000.0
DEFAULT_MAX_EVENT_LINE_BYTES = 8 * 1024**2
DEFAULT_MAX_LABEL_ROWS_PER_FILE = 1_000_000
DEFAULT_MAX_TOTAL_LABEL_ROWS = 5_000_000
DEFAULT_MAX_TOTAL_EVENTS = 50_000_000
DEFAULT_MAX_ARCHIVE_MEMBERS = 250_000
_TESTBED_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


class AitDatasetError(ValueError):
    """The AIT archive, mirrored labels, or configured resource bounds are invalid."""


def _json_object_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AitDatasetError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _sha256_path(path: Path, *, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            total += len(chunk)
            if total > max_bytes:
                raise AitDatasetError(
                    f"archive exceeds the configured compressed-byte limit ({max_bytes})"
                )
            digest.update(chunk)
    return digest.hexdigest(), total


def _safe_member_name(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise AitDatasetError("ZIP member has an invalid path")
    raw_parts = name.split("/")
    if any(part in {"", ".", ".."} for part in raw_parts):
        raise AitDatasetError(f"ZIP member path is not canonical: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute():
        raise AitDatasetError(f"absolute ZIP member path is forbidden: {name!r}")
    return path


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    unix_mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(unix_mode)


def _mapped_gather_name(label_name: str) -> str:
    path = _safe_member_name(label_name)
    parts = list(path.parts)
    indices = [index for index, value in enumerate(parts) if value == "labels"]
    if len(indices) != 1:
        raise AitDatasetError(
            f"ground-truth member must contain exactly one 'labels' path segment: {label_name}"
        )
    index = indices[0]
    if index + 2 >= len(parts) or parts[index + 1] == "logs":
        # The expected shape is <testbed>/labels/<host>/logs/<file>.
        # A host directory must exist between labels/ and logs/.
        raise AitDatasetError(f"ground-truth member is not under labels/<host>/logs/: {label_name}")
    parts[index] = "gather"
    gather_name = PurePosixPath(*parts).as_posix()
    if "logs" not in parts[index + 2 :]:
        raise AitDatasetError(f"ground-truth member has no host log path: {label_name}")
    return gather_name


def _host_from_gather_name(gather_name: str) -> str:
    parts = _safe_member_name(gather_name).parts
    try:
        index = parts.index("gather")
    except ValueError as exc:
        raise AitDatasetError(f"paired log path has no gather directory: {gather_name}") from exc
    if index + 2 >= len(parts) or parts[index + 2] != "logs":
        raise AitDatasetError(
            f"paired log path must use gather/<host>/logs/: {gather_name}"
        )
    return parts[index + 1]


def _read_ground_truth(
    archive: zipfile.ZipFile,
    label_info: zipfile.ZipInfo,
    *,
    max_member_bytes: int,
    max_compression_ratio: float,
    max_line_bytes: int,
    max_records: int,
) -> tuple[dict[int, dict[str, Any]], str, int]:
    if label_info.file_size > max_member_bytes:
        raise AitDatasetError(f"ground-truth member exceeds size limit: {label_info.filename}")
    if label_info.flag_bits & 0x1:
        raise AitDatasetError(f"encrypted ZIP member is unsupported: {label_info.filename}")
    if label_info.file_size and (
        label_info.compress_size == 0
        or label_info.file_size / max(label_info.compress_size, 1) > max_compression_ratio
    ):
        raise AitDatasetError(f"ground-truth member compression ratio is unsafe: {label_info.filename}")

    labels: dict[int, dict[str, Any]] = {}
    digest = hashlib.sha256()
    total = 0
    try:
        with archive.open(label_info, "r") as source:
            while raw_line := source.readline(max_line_bytes + 1):
                if len(raw_line) > max_line_bytes:
                    raise AitDatasetError(
                        f"ground-truth line exceeds {max_line_bytes} bytes in {label_info.filename}"
                    )
                total += len(raw_line)
                if total > max_member_bytes:
                    raise AitDatasetError(
                        f"ground-truth member expanded beyond the configured size limit: {label_info.filename}"
                    )
                digest.update(raw_line)
                if not raw_line.strip():
                    continue
                try:
                    row = json.loads(
                        raw_line.decode("utf-8"),
                        object_pairs_hook=_json_object_no_duplicates,
                    )
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise AitDatasetError(
                        f"invalid JSONL ground-truth record in {label_info.filename}"
                    ) from exc
                if not isinstance(row, dict):
                    raise AitDatasetError(
                        f"ground-truth record must be a JSON object in {label_info.filename}"
                    )
                line_number = row.get("line")
                if isinstance(line_number, bool) or not isinstance(line_number, int) or line_number < 1:
                    raise AitDatasetError(
                        f"ground-truth line must be a positive integer in {label_info.filename}"
                    )
                names = row.get("labels")
                if (
                    not isinstance(names, list)
                    or not names
                    or any(not isinstance(name, str) or not name.strip() for name in names)
                    or len(set(names)) != len(names)
                ):
                    raise AitDatasetError(
                        f"ground-truth labels must be unique non-empty strings in {label_info.filename}"
                    )
                rules = row.get("rules", {})
                if not isinstance(rules, dict):
                    raise AitDatasetError(
                        f"ground-truth rules must be an object in {label_info.filename}"
                    )
                normalized_rules: dict[str, list[str]] = {}
                for label, rule_ids in rules.items():
                    if label not in names or not isinstance(rule_ids, list):
                        raise AitDatasetError(
                            f"ground-truth rules do not match labels in {label_info.filename}"
                        )
                    if any(not isinstance(rule_id, str) or not rule_id.strip() for rule_id in rule_ids):
                        raise AitDatasetError(
                            f"ground-truth rule IDs must be non-empty strings in {label_info.filename}"
                        )
                    normalized_rules[label] = list(rule_ids)
                if line_number in labels:
                    raise AitDatasetError(
                        f"duplicate ground-truth line {line_number} in {label_info.filename}"
                    )
                if len(labels) >= max_records:
                    raise AitDatasetError(
                        f"ground-truth member exceeds the {max_records}-record limit: {label_info.filename}"
                    )
                labels[line_number] = {
                    "labels": list(names),
                    "rules": normalized_rules,
                }
    except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
        raise AitDatasetError(
            f"failed to read ground-truth member {label_info.filename}"
        ) from exc
    return labels, digest.hexdigest(), total


def _write_event(
    writer: TextIO,
    *,
    archive_sha256: str,
    testbed: str,
    gather_name: str,
    host: str,
    line_number: int,
    raw_line: bytes,
    annotation: dict[str, Any] | None,
) -> None:
    labels = annotation["labels"] if annotation else []
    rules = annotation["rules"] if annotation else {}
    sample_material = (
        f"{archive_sha256}\0{testbed}\0{gather_name}\0{line_number}".encode("utf-8")
    )
    event_bytes = raw_line.rstrip(b"\r\n")
    record = {
        "sample_id": hashlib.sha256(sample_material).hexdigest(),
        "dataset_id": f"{DATASET_ID}:{testbed}",
        "dataset_version": DATASET_VERSION,
        "dataset_kind": "synthetic_testbed",
        "testbed": testbed,
        "group_id": testbed,
        "host_id": host,
        "source_log_path": gather_name,
        "line_number": line_number,
        "label": 1 if labels else 0,
        "label_name": "attack" if labels else "normal",
        "label_source": "ait_v2.1_mirrored_line_ground_truth",
        "attack_step_labels": labels,
        "labeling_rules": rules,
        "raw_event_base64": base64.b64encode(event_bytes).decode("ascii"),
        "raw_event": event_bytes.decode("utf-8", errors="replace"),
    }
    writer.write(json.dumps(record, sort_keys=True, ensure_ascii=True) + "\n")


def export_ait_archive(
    archive_path: str | Path,
    output_directory: str | Path,
    *,
    testbed: str,
    max_archive_bytes: int = DEFAULT_MAX_ARCHIVE_BYTES,
    max_member_bytes: int = DEFAULT_MAX_MEMBER_BYTES,
    max_total_expanded_bytes: int = DEFAULT_MAX_TOTAL_EXPANDED_BYTES,
    max_compression_ratio: float = DEFAULT_MAX_COMPRESSION_RATIO,
    max_event_line_bytes: int = DEFAULT_MAX_EVENT_LINE_BYTES,
    max_label_rows_per_file: int = DEFAULT_MAX_LABEL_ROWS_PER_FILE,
    max_total_events: int = DEFAULT_MAX_TOTAL_EVENTS,
    max_archive_members: int = DEFAULT_MAX_ARCHIVE_MEMBERS,
    max_total_label_rows: int = DEFAULT_MAX_TOTAL_LABEL_ROWS,
) -> dict[str, Any]:
    """Stream paired AIT log/label ZIP members into a deterministic JSONL.GZ export.

    The output directory is created atomically and must not already exist.
    Unpaired logs are excluded, not silently assigned the normal label.
    """
    if not isinstance(testbed, str) or not _TESTBED_ID.fullmatch(testbed):
        raise AitDatasetError("testbed must be a simple lowercase identifier such as shaw")
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value <= 0
        for value in (
            max_archive_bytes,
            max_member_bytes,
            max_total_expanded_bytes,
            max_event_line_bytes,
            max_label_rows_per_file,
            max_total_events,
            max_archive_members,
            max_total_label_rows,
        )
    ):
        raise AitDatasetError("byte, row and event limits must be positive integers")
    if (
        isinstance(max_compression_ratio, bool)
        or not isinstance(max_compression_ratio, (int, float))
        or not math.isfinite(max_compression_ratio)
        or max_compression_ratio <= 1
    ):
        raise AitDatasetError("maximum compression ratio must be finite and greater than one")

    archive_candidate = Path(archive_path).expanduser()
    if archive_candidate.is_symlink():
        raise AitDatasetError("AIT input must not be a symbolic link")
    archive_file = archive_candidate.resolve(strict=True)
    if not archive_file.is_file():
        raise AitDatasetError("AIT input must be a regular ZIP file")
    archive_digest, archive_bytes = _sha256_path(archive_file, max_bytes=max_archive_bytes)
    destination = Path(output_directory).expanduser().absolute()
    if destination.exists():
        raise AitDatasetError("output directory already exists; refusing to overwrite prior evidence")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".ait-lds-export-", dir=destination.parent))
    os.chmod(staging, stat.S_IRWXU)

    result: dict[str, Any] = {}
    try:
        with zipfile.ZipFile(archive_file, "r") as archive:
            infos = archive.infolist()
            if len(infos) > max_archive_members:
                raise AitDatasetError(
                    f"ZIP contains {len(infos)} members, exceeding the {max_archive_members}-member limit"
                )
            by_name: dict[str, zipfile.ZipInfo] = {}
            for info in infos:
                if info.is_dir():
                    continue
                _safe_member_name(info.filename)
                if info.filename in by_name:
                    raise AitDatasetError(f"duplicate ZIP member name: {info.filename}")
                if _is_symlink(info):
                    raise AitDatasetError(f"symbolic-link ZIP member is forbidden: {info.filename}")
                by_name[info.filename] = info
            label_infos = [
                info for name, info in by_name.items()
                if "labels" in _safe_member_name(name).parts
            ]
            mismatched_testbeds = sorted({
                _safe_member_name(info.filename).parts[0]
                for info in label_infos
                if _safe_member_name(info.filename).parts[0] != testbed
            })
            if mismatched_testbeds:
                raise AitDatasetError(
                    "archive contains labelled files from testbed(s) that do not match "
                    f"the requested testbed {testbed}: {', '.join(mismatched_testbeds[:5])}"
                )
            if not label_infos:
                raise AitDatasetError("AIT archive contains no mirrored labels/ ground-truth files")

            paired: list[tuple[zipfile.ZipInfo, zipfile.ZipInfo, str]] = []
            total_expanded = 0
            for label_info in sorted(label_infos, key=lambda item: item.filename):
                gather_name = _mapped_gather_name(label_info.filename)
                log_info = by_name.get(gather_name)
                if log_info is None:
                    raise AitDatasetError(
                        f"ground-truth file has no mirrored gather log: {label_info.filename}"
                    )
                if log_info.flag_bits & 0x1:
                    raise AitDatasetError(f"encrypted ZIP member is unsupported: {gather_name}")
                for info in (label_info, log_info):
                    if info.file_size > max_member_bytes:
                        raise AitDatasetError(f"ZIP member exceeds size limit: {info.filename}")
                    if info.file_size and (
                        info.compress_size == 0
                        or info.file_size / max(info.compress_size, 1) > max_compression_ratio
                    ):
                        raise AitDatasetError(f"ZIP member compression ratio is unsafe: {info.filename}")
                    total_expanded += info.file_size
                if total_expanded > max_total_expanded_bytes:
                    raise AitDatasetError("paired dataset members exceed the configured expanded-byte budget")
                paired.append((label_info, log_info, gather_name))

            if not paired:
                raise AitDatasetError("AIT archive contains no valid gather/labels pairs")

            aggregate = Counter()
            label_frequency: Counter[str] = Counter()
            total_label_rows = 0
            file_manifest: list[dict[str, Any]] = []
            events_path = staging / "events.jsonl.gz"
            with events_path.open("wb") as binary_output:
                with gzip.GzipFile(
                    filename="",
                    mode="wb",
                    compresslevel=6,
                    fileobj=binary_output,
                    mtime=0,
                ) as compressed:
                    with io.TextIOWrapper(compressed, encoding="utf-8", newline="\n") as writer:
                        for label_info, log_info, gather_name in paired:
                            remaining_label_rows = max_total_label_rows - total_label_rows
                            if remaining_label_rows <= 0:
                                raise AitDatasetError(
                                    f"archive exceeds the {max_total_label_rows}-label-row limit"
                                )
                            annotations, labels_sha, _label_size = _read_ground_truth(
                                archive,
                                label_info,
                                max_member_bytes=max_member_bytes,
                                max_compression_ratio=max_compression_ratio,
                                max_line_bytes=max_event_line_bytes,
                                max_records=min(max_label_rows_per_file, remaining_label_rows),
                            )
                            total_label_rows += len(annotations)
                            host = _host_from_gather_name(gather_name)
                            log_digest = hashlib.sha256()
                            log_lines = 0
                            attack_lines = 0
                            normal_lines = 0
                            try:
                                with archive.open(log_info, "r") as log_stream:
                                    while raw_line := log_stream.readline(max_event_line_bytes + 1):
                                        if len(raw_line) > max_event_line_bytes:
                                            raise AitDatasetError(
                                                f"log line exceeds {max_event_line_bytes} bytes in {gather_name}"
                                            )
                                        log_lines += 1
                                        if aggregate["log_lines"] + log_lines > max_total_events:
                                            raise AitDatasetError(
                                                f"archive exceeds the {max_total_events}-event limit"
                                            )
                                        log_digest.update(raw_line)
                                        annotation = annotations.get(log_lines)
                                        if annotation is None:
                                            normal_lines += 1
                                        else:
                                            attack_lines += 1
                                            label_frequency.update(annotation["labels"])
                                        _write_event(
                                            writer,
                                            archive_sha256=archive_digest,
                                            testbed=testbed,
                                            gather_name=gather_name,
                                            host=host,
                                            line_number=log_lines,
                                            raw_line=raw_line,
                                            annotation=annotation,
                                        )
                            except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
                                raise AitDatasetError(
                                    f"failed to read paired gather log {gather_name}"
                                ) from exc
                            out_of_range = sorted(
                                line_number for line_number in annotations if line_number > log_lines
                            )
                            if out_of_range:
                                raise AitDatasetError(
                                    f"ground-truth line {out_of_range[0]} exceeds {log_lines} lines in {gather_name}"
                                )
                            aggregate.update({
                                "log_files": 1,
                                "log_lines": log_lines,
                                "attack_lines": attack_lines,
                                "normal_lines": normal_lines,
                            })
                            file_manifest.append({
                                "gather_path": gather_name,
                                "labels_path": label_info.filename,
                                "host_id": host,
                                "log_sha256": log_digest.hexdigest(),
                                "labels_sha256": labels_sha,
                                "log_lines": log_lines,
                                "attack_lines": attack_lines,
                                "normal_lines": normal_lines,
                                "label_rows": len(annotations),
                            })
                binary_output.flush()
                os.fsync(binary_output.fileno())
            os.chmod(events_path, stat.S_IRUSR | stat.S_IWUSR)

        events_digest, events_bytes = _sha256_path(
            events_path,
            max_bytes=max_total_expanded_bytes,
        )
        result = {
            "dataset_id": f"{DATASET_ID}:{testbed}",
            "dataset_name": "AIT Log Data Set",
            "dataset_version": DATASET_VERSION,
            "doi": DATASET_DOI,
            "source_url": DATASET_URL,
            "dataset_kind": "synthetic_testbed",
            "license": DATASET_LICENSE,
            "testbed": testbed,
            "source_archive_sha256": archive_digest,
            "source_archive_size_bytes": archive_bytes,
            "archive_member_count": len(infos),
            "events_jsonl_gzip_sha256": events_digest,
            "events_jsonl_gzip_size_bytes": events_bytes,
            "paired_log_file_count": aggregate["log_files"],
            "label_row_count": total_label_rows,
            "event_count": aggregate["log_lines"],
            "attack_event_count": aggregate["attack_lines"],
            "normal_event_count": aggregate["normal_lines"],
            "attack_step_counts": dict(sorted(label_frequency.items())),
            "label_semantics": (
                "A line with a non-empty publisher ground-truth labels array is attack-labelled. "
                "An unannotated line is normal only within a log file explicitly mirrored under "
                "labels/ and paired to that exact gather/ member. Unpaired logs are excluded."
            ),
            "evaluation_boundary": {
                "real_telemetry": False,
                "production_ground_truth": False,
                "eligible_for_primary_real_world_detection_claims": False,
                "eligible_for_controlled_synthetic_testbed_validation": True,
                "warning": (
                    "Labels are publisher rule-based scenario annotations. This export tests "
                    "controlled attack-step integration and parser/worker contracts; it does not "
                    "establish production detection accuracy or independent human adjudication."
                ),
            },
            "file_manifest": file_manifest,
        }
        manifest_path = staging / "manifest.json"
        with manifest_path.open("w", encoding="utf-8", newline="\n") as manifest_file:
            json.dump(result, manifest_file, indent=2, sort_keys=True, ensure_ascii=True)
            manifest_file.write("\n")
            manifest_file.flush()
            os.fsync(manifest_file.fileno())
        os.chmod(manifest_path, stat.S_IRUSR | stat.S_IWUSR)
        if destination.exists():
            raise AitDatasetError("output directory appeared during export; refusing to replace it")
        os.replace(staging, destination)
        result["output_directory"] = str(destination)
        result["events_path"] = str(destination / "events.jsonl.gz")
        result["manifest_path"] = str(destination / "manifest.json")
        return result
    except (AitDatasetError, zipfile.BadZipFile):
        shutil.rmtree(staging)
        raise
    except Exception:
        shutil.rmtree(staging)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stream a local AIT-LDS v2.1 ZIP into attack-step-labelled JSONL.GZ. "
            "This is a synthetic testbed adapter, not real telemetry evaluation."
        )
    )
    parser.add_argument("--archive", required=True, help="local AIT-LDS v2.1 ZIP for one testbed")
    parser.add_argument("--testbed", required=True, help="testbed identifier such as shaw or wilson")
    parser.add_argument("--output-dir", required=True, help="new output directory; existing paths are refused")
    parser.add_argument("--max-archive-bytes", type=int, default=DEFAULT_MAX_ARCHIVE_BYTES)
    parser.add_argument("--max-member-bytes", type=int, default=DEFAULT_MAX_MEMBER_BYTES)
    parser.add_argument("--max-total-expanded-bytes", type=int, default=DEFAULT_MAX_TOTAL_EXPANDED_BYTES)
    parser.add_argument("--max-compression-ratio", type=float, default=DEFAULT_MAX_COMPRESSION_RATIO)
    parser.add_argument("--max-event-line-bytes", type=int, default=DEFAULT_MAX_EVENT_LINE_BYTES)
    parser.add_argument("--max-label-rows-per-file", type=int, default=DEFAULT_MAX_LABEL_ROWS_PER_FILE)
    parser.add_argument("--max-total-events", type=int, default=DEFAULT_MAX_TOTAL_EVENTS)
    parser.add_argument("--max-archive-members", type=int, default=DEFAULT_MAX_ARCHIVE_MEMBERS)
    parser.add_argument("--max-total-label-rows", type=int, default=DEFAULT_MAX_TOTAL_LABEL_ROWS)
    args = parser.parse_args(argv)

    report = export_ait_archive(
        args.archive,
        args.output_dir,
        testbed=args.testbed,
        max_archive_bytes=args.max_archive_bytes,
        max_member_bytes=args.max_member_bytes,
        max_total_expanded_bytes=args.max_total_expanded_bytes,
        max_compression_ratio=args.max_compression_ratio,
        max_event_line_bytes=args.max_event_line_bytes,
        max_label_rows_per_file=args.max_label_rows_per_file,
        max_total_events=args.max_total_events,
        max_archive_members=args.max_archive_members,
        max_total_label_rows=args.max_total_label_rows,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
