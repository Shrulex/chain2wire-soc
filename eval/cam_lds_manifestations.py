"""Inventory CAM-LDS v2 filtered step manifestations and external ground-truth labels.

This tool never extracts archive members and never writes raw log lines or command values.
It hashes step-group files, preserves multi-label step membership and all attack-time intervals,
and reports exact-content duplicates to support leakage-safe grouped evaluation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import stat
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

DATASET_ID = "cam-lds-v2"
ZENODO_RECORD = "https://zenodo.org/records/18861762"
FILTERED_ARCHIVE_MD5 = "cfc14140b2e396a60989b8379eafca1f"
LABELS_SOURCE_REPOSITORY = "ait-aecid/attack-manifestations-interpretation"
LABELS_SOURCE_COMMIT = "42bbd2cf8409f64a1e6c8fc936c91725e8c558b2"
LABELS_GIT_BLOB_SHA1 = "556d3ffb0b231bfef752991b838fdaeff6861c37"
ATTACK_TIMES_GIT_BLOB_SHA1 = "070d86ac8aae1a941d366d3dff40a09724dd3221"
TECHNIQUE_RE = re.compile(r"^T\d{4}(?:\.\d{3})?$")
MAX_FILES = 100_000
MAX_MEMBER_BYTES = 512 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED_BYTES = 12 * 1024 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200
CHUNK_BYTES = 1024 * 1024


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def _normalize_member_path(raw_name: str) -> str:
    if not raw_name or raw_name.startswith("/") or "\\" in raw_name:
        raise ValueError(f"unsafe ZIP member path: {raw_name!r}")
    stripped = raw_name[:-1] if raw_name.endswith("/") else raw_name
    parts = stripped.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"non-canonical or traversal ZIP member path: {raw_name!r}")
    path = PurePosixPath(*parts)
    if path.is_absolute():
        raise ValueError(f"absolute ZIP member path: {raw_name!r}")
    return path.as_posix()


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


def _step_key_and_host(member: str) -> tuple[str | None, str | None]:
    parts = PurePosixPath(member).parts
    try:
        index = parts.index("steps")
    except ValueError:
        return None, None
    if index + 1 >= len(parts):
        return None, None
    step_key = parts[index + 1]
    host_group = parts[index + 2] if index + 2 < len(parts) else "unknown"
    return step_key, host_group


def _source_kind(member: str) -> str:
    name = member.lower()
    basename = PurePosixPath(name).name
    if name.endswith("/audit/audit.log") or "/audit/audit.log." in name:
        return "auditd"
    if basename in {"eve.json", "eve.json.1"}:
        return "suricata"
    if basename in {"alerts.json", "alerts.log"}:
        return "wazuh"
    if basename == "auth.log" or basename.startswith("auth.log.") or basename == "secure":
        return "authentication"
    if basename in {"kern.log", "dmesg"}:
        return "kernel"
    if "access.log" in basename:
        return "web_access"
    if "error.log" in basename:
        return "web_error"
    if basename.endswith(".json") or basename.endswith(".jsonl"):
        return "json"
    if basename.endswith(".xml"):
        return "xml"
    if basename.endswith(".csv") or basename.endswith(".tsv"):
        return "delimited"
    if ".log" in basename:
        return "text_log"
    return "other"


def _extension(member: str) -> str:
    name = PurePosixPath(member).name.lower()
    for suffix in (".jsonl", ".json", ".xml", ".csv", ".tsv", ".gz", ".xz"):
        if name.endswith(suffix):
            return suffix
    if ".log" in name:
        return ".log"
    return PurePosixPath(name).suffix or "[no_extension]"


def _load_labels(path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    raw = path.read_bytes()
    labels_obj = json.loads(raw.decode("utf-8"))
    if not isinstance(labels_obj, dict):
        raise ValueError("labels.json must contain an object keyed by scenario_variant-event_id")

    labels: dict[str, dict[str, Any]] = {}
    technique_support: Counter[str] = Counter()
    top_level_support: Counter[str] = Counter()
    tactic_support: Counter[str] = Counter()
    step_counts_by_scenario: Counter[str] = Counter()
    multi_label_steps = 0

    for key, value in labels_obj.items():
        if not isinstance(value, dict):
            raise ValueError(f"label entry {key!r} must be an object")
        scenario_variant = str(value.get("scenario_variant", ""))
        event_id = str(value.get("event_id", ""))
        if not scenario_variant or not event_id or f"{scenario_variant}-{event_id}" != key:
            raise ValueError(f"label key does not match scenario_variant/event_id: {key!r}")
        metadata = value.get("metadata")
        if not isinstance(metadata, dict) or not metadata:
            raise ValueError(f"label entry {key!r} has no technique metadata")

        technique_ids = sorted(metadata)
        if any(not TECHNIQUE_RE.fullmatch(item) for item in technique_ids):
            raise ValueError(f"invalid ATT&CK technique ID in label entry {key!r}")
        tactics: set[str] = set()
        names: dict[str, str] = {}
        top_ids = {item.split(".")[0] for item in technique_ids}
        for technique_id, detail in metadata.items():
            if not isinstance(detail, dict):
                raise ValueError(f"invalid metadata for {key!r}/{technique_id}")
            names[technique_id] = str(detail.get("technique_name", ""))
            for tactic in detail.get("tactics", []):
                if isinstance(tactic, str) and tactic:
                    tactics.add(tactic)
            technique_support[technique_id] += 1
        for top_id in top_ids:
            top_level_support[top_id] += 1
        for tactic in tactics:
            tactic_support[tactic] += 1
        if len(technique_ids) > 1:
            multi_label_steps += 1
        scenario_id = scenario_variant.split("_", 1)[0]
        step_counts_by_scenario[scenario_id] += 1
        labels[key] = {
            "scenario_variant": scenario_variant,
            "scenario_id": scenario_id,
            "event_id": event_id,
            "technique_ids": technique_ids,
            "top_level_technique_ids": sorted(top_ids),
            "tactics": sorted(tactics),
            "technique_names": names,
            "multi_label": len(technique_ids) > 1,
        }

    summary = {
        "labels_json_sha256": hashlib.sha256(raw).hexdigest(),
        "labels_json_git_blob_sha1": _git_blob_sha1(raw),
        "label_step_count": len(labels),
        "scenario_variant_count": len({item["scenario_variant"] for item in labels.values()}),
        "scenario_count": len(step_counts_by_scenario),
        "technique_id_count": len(technique_support),
        "top_level_technique_count": len(top_level_support),
        "tactic_count": len(tactic_support),
        "multi_label_step_count": multi_label_steps,
        "step_counts_by_scenario": dict(sorted(step_counts_by_scenario.items())),
        "technique_support": dict(sorted(technique_support.items())),
        "top_level_technique_support": dict(sorted(top_level_support.items())),
        "tactic_support": dict(sorted(tactic_support.items())),
        "techniques_with_support_below_five": sorted(
            technique for technique, count in technique_support.items() if count < 5
        ),
    }
    return labels, summary


def _load_attack_times(path: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines(), delimiter=";")
    required = {"scenario", "techniques", "event_id", "start", "end"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError("attack_times.csv is missing required columns")

    intervals: dict[str, list[dict[str, Any]]] = defaultdict(list)
    interval_count = 0
    multi_label_interval_rows = 0
    for line_number, row in enumerate(reader, start=2):
        scenario = str(row.get("scenario", "")).strip()
        event_id = str(row.get("event_id", "")).strip()
        if not scenario or not event_id:
            raise ValueError(f"attack_times.csv has an empty scenario/event_id at line {line_number}")
        key = f"{scenario}-{event_id}"
        technique_ids = sorted(set(item for item in str(row.get("techniques", "")).split("_") if item))
        if not technique_ids or any(not TECHNIQUE_RE.fullmatch(item) for item in technique_ids):
            raise ValueError(f"invalid technique list for {key!r} at line {line_number}")
        try:
            start = float(row["start"])
            end = float(row["end"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid start/end interval for {key!r} at line {line_number}") from exc
        if not math.isfinite(start) or not math.isfinite(end) or end < start:
            raise ValueError(f"invalid time interval for {key!r} at line {line_number}")
        intervals[key].append({
            "start_epoch": round(start, 6),
            "end_epoch": round(end, 6),
            "duration_seconds": round(end - start, 6),
            "technique_ids": technique_ids,
        })
        interval_count += 1
        multi_label_interval_rows += int(len(technique_ids) > 1)

    for key in intervals:
        intervals[key].sort(key=lambda item: (item["start_epoch"], item["end_epoch"]))

    summary = {
        "attack_times_csv_sha256": hashlib.sha256(raw).hexdigest(),
        "attack_times_csv_git_blob_sha1": _git_blob_sha1(raw),
        "attack_time_interval_row_count": interval_count,
        "attack_time_unique_step_key_count": len(intervals),
        "multi_label_interval_row_count": multi_label_interval_rows,
        "step_keys_with_multiple_intervals": sum(len(items) > 1 for items in intervals.values()),
    }
    return dict(intervals), summary


def build_manifestation_manifest(
    archive_path: str | Path,
    *,
    expected_md5: str,
    labels_json_path: str | Path,
    attack_times_csv_path: str | Path,
    expected_labels_blob_sha1: str = LABELS_GIT_BLOB_SHA1,
    expected_attack_times_blob_sha1: str = ATTACK_TIMES_GIT_BLOB_SHA1,
) -> dict[str, Any]:
    archive_path = Path(archive_path)
    labels_path = Path(labels_json_path)
    attack_times_path = Path(attack_times_csv_path)
    for required_path in (archive_path, labels_path, attack_times_path):
        if not required_path.is_file():
            raise FileNotFoundError(required_path)

    labels, label_summary = _load_labels(labels_path)
    intervals, interval_summary = _load_attack_times(attack_times_path)
    if label_summary["labels_json_git_blob_sha1"] != expected_labels_blob_sha1:
        raise ValueError("labels.json Git blob SHA-1 does not match pinned upstream source")
    if interval_summary["attack_times_csv_git_blob_sha1"] != expected_attack_times_blob_sha1:
        raise ValueError("attack_times.csv Git blob SHA-1 does not match pinned upstream source")

    label_keys = set(labels)
    interval_keys = set(intervals)
    if label_keys != interval_keys:
        raise ValueError(
            "labels.json and attack_times.csv step keys differ: "
            f"labels_without_intervals={sorted(label_keys - interval_keys)[:20]}, "
            f"intervals_without_labels={sorted(interval_keys - label_keys)[:20]}"
        )
    for key, rows in intervals.items():
        expected_techniques = set(labels[key]["technique_ids"])
        for row in rows:
            if set(row["technique_ids"]) != expected_techniques:
                raise ValueError(f"technique-set mismatch between labels and attack_times for {key!r}")

    archive_sha = hashlib.sha256()
    archive_md5 = hashlib.md5(usedforsecurity=False)
    with archive_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
            archive_sha.update(chunk)
            archive_md5.update(chunk)
    if archive_md5.hexdigest().lower() != expected_md5.lower():
        raise ValueError("manifestations archive MD5 does not match pinned Zenodo source")

    step_files: dict[str, list[dict[str, Any]]] = defaultdict(list)
    content_index: dict[str, list[dict[str, str]]] = defaultdict(list)
    file_count = 0
    total_uncompressed_bytes = 0
    step_uncompressed_bytes = 0
    non_step_file_count = 0
    normalized_paths: set[str] = set()
    source_counts: Counter[str] = Counter()
    extension_counts: Counter[str] = Counter()
    host_group_counts: Counter[str] = Counter()

    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_FILES:
            raise ValueError(f"archive has too many members: {len(infos)}")
        for info in infos:
            member = _normalize_member_path(info.filename)
            if member in normalized_paths:
                raise ValueError(f"duplicate normalized ZIP member path: {member!r}")
            normalized_paths.add(member)
            if info.is_dir():
                continue
            if _is_symlink(info):
                raise ValueError(f"symbolic link ZIP member is not allowed: {member!r}")
            if info.flag_bits & 0x1:
                raise ValueError(f"encrypted ZIP member is not allowed: {member!r}")
            if info.file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"ZIP member exceeds size limit: {member!r}")
            if info.file_size and info.compress_size == 0:
                raise ValueError(f"invalid zero-compressed-size ZIP member: {member!r}")
            if info.compress_size and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                raise ValueError(f"suspicious compression ratio for ZIP member: {member!r}")
            total_uncompressed_bytes += info.file_size
            if total_uncompressed_bytes > MAX_TOTAL_UNCOMPRESSED_BYTES:
                raise ValueError("archive exceeds total uncompressed size limit")
            file_count += 1
            step_key, host_group = _step_key_and_host(member)
            if step_key is None:
                non_step_file_count += 1
                continue
            if step_key not in labels:
                raise ValueError(f"manifestations step directory has no ground-truth label: {step_key!r}")

            digest = hashlib.sha256()
            newline_count = 0
            bytes_read = 0
            with archive.open(info, "r") as member_stream:
                for chunk in iter(lambda: member_stream.read(CHUNK_BYTES), b""):
                    digest.update(chunk)
                    bytes_read += len(chunk)
                    newline_count += chunk.count(b"\n")
            if bytes_read != info.file_size:
                raise ValueError(f"ZIP member size mismatch while streaming: {member!r}")
            member_sha = digest.hexdigest()
            step_uncompressed_bytes += bytes_read
            source = _source_kind(member)
            extension = _extension(member)
            entry = {
                "path": member,
                "sha256": member_sha,
                "size_bytes": bytes_read,
                "newline_count": newline_count,
                "extension": extension,
                "source": source,
                "host_path_group": host_group or "unknown",
                "is_attacker_host": host_group == "attacker",
            }
            step_files[step_key].append(entry)
            content_index[member_sha].append({"step_key": step_key, "path": member})
            source_counts[source] += 1
            extension_counts[extension] += 1
            host_group_counts[host_group or "unknown"] += 1

    archive_step_keys = set(step_files)
    missing_manifestation_keys = sorted(label_keys - archive_step_keys)
    unknown_manifestation_keys = sorted(archive_step_keys - label_keys)
    if unknown_manifestation_keys:
        raise ValueError(f"unlabelled step folders in manifestations archive: {unknown_manifestation_keys[:20]}")

    step_manifest = []
    for key in sorted(step_files):
        label = labels[key]
        files = sorted(step_files[key], key=lambda item: item["path"])
        source_per_step = Counter(item["source"] for item in files)
        host_groups = sorted({item["host_path_group"] for item in files})
        step_manifest.append({
            "step_key": key,
            "scenario_variant": label["scenario_variant"],
            "scenario_id": label["scenario_id"],
            "event_id": label["event_id"],
            "technique_ids": label["technique_ids"],
            "top_level_technique_ids": label["top_level_technique_ids"],
            "tactics": label["tactics"],
            "technique_names": label["technique_names"],
            "multi_label": label["multi_label"],
            "time_intervals": intervals[key],
            "host_path_groups": host_groups,
            "source_counts": dict(sorted(source_per_step.items())),
            "file_count": len(files),
            "total_bytes": sum(item["size_bytes"] for item in files),
            "unique_content_hash_count": len({item["sha256"] for item in files}),
            "files": files,
        })

    duplicate_groups = []
    duplicate_file_count = 0
    cross_step_duplicate_hash_groups = 0
    cross_variant_duplicate_hash_groups = 0
    for content_sha, members in sorted(content_index.items()):
        if len(members) < 2:
            continue
        duplicate_file_count += len(members) - 1
        step_keys = sorted({item["step_key"] for item in members})
        variants = sorted({labels[key]["scenario_variant"] for key in step_keys})
        if len(step_keys) > 1:
            cross_step_duplicate_hash_groups += 1
        if len(variants) > 1:
            cross_variant_duplicate_hash_groups += 1
        duplicate_groups.append({
            "content_sha256": content_sha,
            "member_count": len(members),
            "step_keys": step_keys,
            "scenario_variants": variants,
            "cross_step": len(step_keys) > 1,
            "cross_variant": len(variants) > 1,
            "paths": [item["path"] for item in members[:20]],
            "paths_truncated": len(members) > 20,
        })

    summary = {
        "archive_member_count": file_count,
        "archive_uncompressed_bytes": total_uncompressed_bytes,
        "step_file_count": sum(len(items) for items in step_files.values()),
        "step_uncompressed_bytes": step_uncompressed_bytes,
        "non_step_file_count": non_step_file_count,
        "manifestation_step_key_count": len(archive_step_keys),
        "label_step_keys_missing_from_archive": missing_manifestation_keys,
        "unknown_manifestation_step_keys": unknown_manifestation_keys,
        "label_coverage": (
            len(archive_step_keys & label_keys) / len(label_keys) if label_keys else 0.0
        ),
        "source_counts": dict(sorted(source_counts.items())),
        "extension_counts": dict(sorted(extension_counts.items())),
        "host_path_group_counts": dict(sorted(host_group_counts.items())),
        "unique_step_file_content_hash_count": len(content_index),
        "duplicate_content_hash_group_count": len(duplicate_groups),
        "duplicate_file_count": duplicate_file_count,
        "cross_step_duplicate_hash_group_count": cross_step_duplicate_hash_groups,
        "cross_variant_duplicate_hash_group_count": cross_variant_duplicate_hash_groups,
    }

    return {
        "manifest_version": "cam-lds-labelled-steps-0.1.0",
        "dataset_id": DATASET_ID,
        "zenodo_record": ZENODO_RECORD,
        "dataset_license": "CC BY 4.0 (Zenodo record declaration)",
        "upstream_label_repository": LABELS_SOURCE_REPOSITORY,
        "upstream_label_commit": LABELS_SOURCE_COMMIT,
        "upstream_label_repository_license": "GPL-3.0; label files fetched ephemerally, not committed",
        "source_archive": archive_path.name,
        "source_archive_md5": archive_md5.hexdigest(),
        "source_archive_sha256": archive_sha.hexdigest(),
        "labels_source": label_summary,
        "attack_times_source": interval_summary,
        "summary": summary,
        "steps": step_manifest,
        "duplicate_content_groups": duplicate_groups,
        "interpretation_boundary": (
            "A step folder is the evaluation sample and carries the dataset's multi-label "
            "technique/tactic metadata. This is step-level supervision, not proof that every "
            "line in every file is a direct consequence of every listed technique. The filtered "
            "archive is a selected attack-manifestation view, not a benign baseline. Exact "
            "content hashes and scenario-variant groups must be respected in train/test splits. "
            "No FPR, specificity or benign-detection claim is supported by this attack-only corpus."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--expected-md5", default=FILTERED_ARCHIVE_MD5)
    parser.add_argument("--labels-json", required=True)
    parser.add_argument("--attack-times-csv", required=True)
    parser.add_argument("--expected-labels-blob-sha1", default=LABELS_GIT_BLOB_SHA1)
    parser.add_argument("--expected-attack-times-blob-sha1", default=ATTACK_TIMES_GIT_BLOB_SHA1)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = build_manifestation_manifest(
        args.archive,
        expected_md5=args.expected_md5,
        labels_json_path=args.labels_json,
        attack_times_csv_path=args.attack_times_csv,
        expected_labels_blob_sha1=args.expected_labels_blob_sha1,
        expected_attack_times_blob_sha1=args.expected_attack_times_blob_sha1,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "cam_lds_labelled_step_manifest_built",
        "step_groups": report["summary"]["manifestation_step_key_count"],
        "labels_covered": report["summary"]["label_coverage"],
        "file_count": report["summary"]["step_file_count"],
        "duplicate_hash_groups": report["summary"]["duplicate_content_hash_group_count"],
        "cross_variant_duplicate_groups": report["summary"]["cross_variant_duplicate_hash_group_count"],
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
