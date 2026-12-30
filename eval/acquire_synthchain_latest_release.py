"""Acquire and audit the publisher's latest SynthChain concept release.

The script downloads the pinned Zenodo record 23884315, verifies both publisher
MD5 values, computes SHA-256, inventories the ZIP without extraction/execution,
summarizes event-step annotation coverage, and extracts text from the published
Artifact Appendix PDF. It never publishes the raw dataset archive.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

RECORD_ID = 23884315
RECORD_API = f"https://zenodo.org/api/records/{RECORD_ID}"
EXPECTED = {
    "SynthChain-CCS26-AE.zip": {
        "size": 37_510_303,
        "md5": "7a88fc85a1996327776d67aca8a46679",
        "max_bytes": 100_000_000,
    },
    "Artifact Appendix.pdf": {
        "size": 429_660,
        "md5": "c6b045aab571c815c7dd63fe8fb0b2f6",
        "max_bytes": 10_000_000,
    },
}
MAX_MEMBERS = 20_000
MAX_UNCOMPRESSED = 2_000_000_000
CHUNK = 1024 * 1024


class AuditError(RuntimeError):
    pass


def read_url(url: str, limit: int) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "Chain2Wire-SOC-research-audit/1.0"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read(limit + 1)
    if len(payload) > limit:
        raise AuditError(f"response exceeds configured limit of {limit} bytes")
    return payload


def resolve_source_file_member(source_path: str, members: list[dict[str, Any]]) -> list[str]:
    """Resolve publisher absolute source paths to archive member paths."""
    normalized = source_path.replace("\\", "/")
    marker = "/sanidata/"
    if marker not in normalized:
        return []
    suffix = normalized.rsplit(marker, 1)[1]
    target = f"/sanidata/{suffix}"
    return sorted(
        member["path"]
        for member in members
        if not member.get("directory")
        and (member["path"] == target.lstrip("/") or member["path"].endswith(target))
    )


def safe_path(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and not re.match(r"^[A-Za-z]:", name)


def get_file_entries(metadata: dict[str, Any]) -> list[dict[str, Any]]:
    section = metadata.get("files", [])
    entries = section.get("entries", []) if isinstance(section, dict) else section
    if not isinstance(entries, list):
        raise AuditError("Zenodo files metadata has an unsupported shape")
    return [item for item in entries if isinstance(item, dict)]


def summarize_ioc_ground_truth(value: Any) -> dict[str, Any]:
    field_names: set[str] = set()
    list_lengths: dict[str, int] = {}
    categorical_counts: dict[str, dict[str, int]] = {}
    safe_categories = {
        "scenario", "scenario_id", "scenario_name", "type", "ioc_type",
        "step", "label", "category", "tactic", "technique",
    }

    def walk(node: Any, path: str = "$") -> None:
        if isinstance(node, list):
            list_lengths[path] = len(node)
            for index, item in enumerate(node):
                walk(item, f"{path}[{index}]")
        elif isinstance(node, dict):
            for key, item in node.items():
                field_names.add(str(key))
                normalized = str(key).strip().lower()
                if normalized in safe_categories and isinstance(item, (str, int, float)):
                    label = str(item)[:120]
                    counts = categorical_counts.setdefault(normalized, {})
                    counts[label] = counts.get(label, 0) + 1
                else:
                    walk(item, f"{path}.{key}")

    walk(value)
    scenario_stats: dict[str, dict[str, Any]] = {}
    if isinstance(value, dict):
        for scenario_id in (f"sc{index}" for index in range(1, 8)):
            scenario = value.get(scenario_id, {})
            files = scenario.get("files", {}) if isinstance(scenario, dict) else {}
            if not isinstance(files, dict):
                continue
            file_count = len(files)
            files_with_iocs = 0
            definition_count = 0
            annotated_line_references = 0
            unique_file_line_records = 0
            for file_info in files.values():
                if not isinstance(file_info, dict):
                    continue
                iocs = file_info.get("iocs", [])
                if not isinstance(iocs, list):
                    continue
                if iocs:
                    files_with_iocs += 1
                definition_count += len(iocs)
                unique_lines: set[str] = set()
                for ioc in iocs:
                    if not isinstance(ioc, dict):
                        continue
                    lines = ioc.get("lines", [])
                    if isinstance(lines, list):
                        annotated_line_references += len(lines)
                        unique_lines.update(str(line) for line in lines)
                unique_file_line_records += len(unique_lines)
            scenario_stats[scenario_id.upper()] = {
                "files": file_count,
                "files_with_iocs": files_with_iocs,
                "files_without_iocs": file_count - files_with_iocs,
                "ioc_definitions": definition_count,
                "annotated_line_references": annotated_line_references,
                "unique_file_line_records": unique_file_line_records,
            }
    metadata = value.get("_metadata", {}) if isinstance(value, dict) else {}
    metadata_summary = {}
    if isinstance(metadata, dict):
        allowed = {
            "total_scenarios", "total_files", "total_files_with_iocs",
            "total_files_without_iocs", "total_unique_ioc_records",
            "line_indexing", "note_on_dedup", "note_on_split_files",
        }
        metadata_summary = {key: metadata[key] for key in allowed if key in metadata}
    return {
        "root_type": type(value).__name__,
        "root_keys": sorted(value) if isinstance(value, dict) else [],
        "field_names": sorted(field_names),
        "list_lengths": list_lengths,
        "metadata_summary": metadata_summary,
        "scenario_stats": scenario_stats,
        "safe_categorical_counts": {
            key: dict(sorted(counts.items()))
            for key, counts in sorted(categorical_counts.items())
        },
        "raw_indicator_values_exported": False,
    }



def resolve_ioc_file_member(scenario_id: str, file_key: str, members: list[dict[str, Any]]) -> list[str]:
    """Resolve an IOC file key to one archive member without basename guessing."""
    normalized = file_key.replace("\\", "/").strip("/")
    if not normalized or ".." in PurePosixPath(normalized).parts:
        return []
    if normalized.startswith("sanidata/"):
        suffix = "/" + normalized
    elif normalized.startswith(scenario_id.lower() + "/"):
        suffix = "/sanidata/" + normalized
    else:
        suffix = f"/sanidata/{scenario_id.lower()}/{normalized}"
    candidates = sorted(
        item["path"] for item in members
        if not item.get("directory") and item["path"].endswith(suffix)
    )
    if candidates:
        return candidates
    # A basename-only metadata key may omit a nested attacker/victim folder.
    # Accept only a unique match within the same scenario directory.
    basename = PurePosixPath(normalized).name
    scenario_marker = f"/sanidata/{scenario_id.lower()}/"
    fallback = sorted(
        item["path"] for item in members
        if not item.get("directory")
        and scenario_marker in "/" + item["path"]
        and PurePosixPath(item["path"]).name == basename
    )
    return fallback


def build_ioc_line_manifest(
    value: Any, archive: zipfile.ZipFile, members: list[dict[str, Any]]
) -> dict[str, Any]:
    """Verify publisher one-indexed IOC line references against exact archive bytes.

    The output contains source-line hashes and safe IOC type metadata only; raw
    IOC values and telemetry lines are never exported.
    """
    if not isinstance(value, dict):
        raise AuditError("IOC ground truth root must be an object")
    manifest: list[dict[str, Any]] = []
    file_reports: list[dict[str, Any]] = []
    totals = {
        "files_with_iocs": 0, "unique_file_line_records": 0,
        "mapped_lines": 0, "missing_or_ambiguous_files": 0,
        "out_of_range_lines": 0, "empty_lines": 0,
        "lines_with_indicator_substring_match": 0,
        "lines_without_indicator_substring_match": 0,
        "lines_without_literal_indicator_value": 0, "invalid_line_references": 0,
        "unsupported_binary_line_references": 0,
    }
    for scenario_id in (f"sc{index}" for index in range(1, 8)):
        scenario = value.get(scenario_id, {})
        if not isinstance(scenario, dict):
            raise AuditError(f"{scenario_id} IOC scenario metadata must be an object")
        files = scenario.get("files", {})
        if not isinstance(files, dict):
            raise AuditError(f"{scenario_id} IOC files metadata is not an object")
        for file_key, file_info in sorted(files.items()):
            if not isinstance(file_info, dict):
                raise AuditError(f"{scenario_id}/{file_key} IOC file metadata must be an object")
            iocs = file_info.get("iocs", [])
            if not isinstance(iocs, list):
                raise AuditError(f"{scenario_id}/{file_key} IOC list has an unsupported shape")
            line_meta: dict[int, dict[str, set[str]]] = {}
            invalid_lines = 0
            for ioc_index, ioc in enumerate(iocs):
                if not isinstance(ioc, dict):
                    raise AuditError(f"{scenario_id}/{file_key} IOC entry {ioc_index} must be an object")
                raw_lines = ioc.get("lines", [])
                if not isinstance(raw_lines, list):
                    invalid_lines += 1
                    continue
                ioc_type = str(ioc.get("type", "unknown"))[:80]
                raw_value = ioc.get("value")
                indicator_value = str(raw_value).strip() if raw_value is not None else ""
                for raw_line in raw_lines:
                    # Do not let bools (int subclasses) or floats be silently
                    # coerced into a different publisher line reference.
                    if isinstance(raw_line, bool) or not isinstance(raw_line, (int, str)):
                        invalid_lines += 1
                        continue
                    if isinstance(raw_line, str) and not raw_line.strip().isdigit():
                        invalid_lines += 1
                        continue
                    try:
                        line_number = int(raw_line)
                    except (TypeError, ValueError):
                        invalid_lines += 1
                        continue
                    if line_number < 1:
                        invalid_lines += 1
                        continue
                    entry = line_meta.setdefault(line_number, {"types": set(), "values": set()})
                    entry["types"].add(ioc_type)
                    if indicator_value:
                        entry["values"].add(indicator_value)
            totals["invalid_line_references"] += invalid_lines
            if not line_meta:
                continue
            totals["files_with_iocs"] += 1
            totals["unique_file_line_records"] += len(line_meta)
            candidates = resolve_ioc_file_member(scenario_id, str(file_key), members)
            file_report = {
                "scenario": scenario_id.upper(),
                "ioc_file_key": str(file_key),
                "archive_member": candidates[0] if len(candidates) == 1 else None,
                "file_resolution": "unique" if len(candidates) == 1 else "ambiguous" if candidates else "missing",
                "unique_positive_lines": len(line_meta),
                "invalid_line_references": invalid_lines,
                "unsupported_line_references": 0,
                "line_indexing_status": "pending",
                "mapped_lines": 0,
                "out_of_range_lines": 0,
                "empty_lines": 0,
                "literal_indicator_matches": 0,
                "literal_indicator_nonmatches": 0,
                "lines_without_literal_indicator": 0,
                "empty_line_references": [],
            }
            if len(candidates) != 1:
                totals["missing_or_ambiguous_files"] += 1
                file_report["line_indexing_status"] = "unresolved_file"
                file_reports.append(file_report)
                continue
            if PurePosixPath(candidates[0]).suffix.lower() in {".parquet", ".arrow", ".feather"}:
                file_report["line_indexing_status"] = "unsupported_binary_format"
                file_report["unsupported_line_references"] = len(line_meta)
                totals["unsupported_binary_line_references"] += len(line_meta)
                file_reports.append(file_report)
                continue
            file_report["line_indexing_status"] = "text_line_indexed"
            requested = set(line_meta)
            inspected = requested | {number - 1 for number in requested if number > 1} | {number + 1 for number in requested}
            found: dict[int, bytes] = {}
            with archive.open(candidates[0]) as source:
                for line_number, raw_line in enumerate(source, start=1):
                    if line_number in inspected:
                        found[line_number] = raw_line
            for line_number, metadata in sorted(line_meta.items()):
                raw_line = found.get(line_number)
                if raw_line is None:
                    file_report["out_of_range_lines"] += 1
                    totals["out_of_range_lines"] += 1
                    continue
                line_hash = hashlib.sha256(raw_line).hexdigest()
                values = metadata["values"]
                if not raw_line.strip():
                    file_report["empty_lines"] += 1
                    totals["empty_lines"] += 1
                    previous_line = found.get(line_number - 1, b"")
                    next_line = found.get(line_number + 1, b"")
                    file_report["empty_line_references"].append({
                        "line_number_1_indexed": line_number,
                        "previous_line_sha256": hashlib.sha256(previous_line).hexdigest() if previous_line else None,
                        "next_line_sha256": hashlib.sha256(next_line).hexdigest() if next_line else None,
                        "previous_literal_indicator_match": any(
                            item.casefold().encode("utf-8") in previous_line.lower()
                            for item in values
                        ),
                        "next_literal_indicator_match": any(
                            item.casefold().encode("utf-8") in next_line.lower()
                            for item in values
                        ),
                    })
                    match_status = "empty"
                elif not values:
                    file_report["lines_without_literal_indicator"] += 1
                    totals["lines_without_literal_indicator_value"] += 1
                    match_status = "no_literal_value_in_metadata"
                elif any(item.casefold().encode("utf-8") in raw_line.lower() for item in values):
                    file_report["literal_indicator_matches"] += 1
                    totals["lines_with_indicator_substring_match"] += 1
                    match_status = "literal_substring_match"
                else:
                    file_report["literal_indicator_nonmatches"] += 1
                    totals["lines_without_indicator_substring_match"] += 1
                    match_status = "no_literal_substring_match"
                file_report["mapped_lines"] += 1
                totals["mapped_lines"] += 1
                manifest.append({
                    "scenario": scenario_id.upper(),
                    "ioc_file_key": str(file_key),
                    "archive_member": candidates[0],
                    "line_number_1_indexed": line_number,
                    "source_line_sha256": line_hash,
                    "ioc_types": sorted(metadata["types"]),
                    "literal_value_match": match_status,
                })
            file_reports.append(file_report)
    expected = (value.get("_metadata") or {}).get("total_unique_ioc_records")
    return {
        "line_index_contract": (value.get("_metadata") or {}).get("line_indexing"),
        "publisher_expected_unique_file_line_records": expected,
        "totals": totals,
        "count_matches_publisher_metadata": expected == totals["unique_file_line_records"],
        "all_archive_members_unique": totals["missing_or_ambiguous_files"] == 0,
        "all_text_line_references_in_range": (
            totals["out_of_range_lines"] == 0
            and totals["mapped_lines"] == totals["unique_file_line_records"] - totals["unsupported_binary_line_references"]
            and totals["invalid_line_references"] == 0
        ),
        "all_references_resolve": (
            totals["mapped_lines"] == totals["unique_file_line_records"]
            and totals["missing_or_ambiguous_files"] == 0
            and totals["out_of_range_lines"] == 0
            and totals["invalid_line_references"] == 0
            and totals["unsupported_binary_line_references"] == 0
        ),
        "all_references_are_nonempty": totals["empty_lines"] == 0,
        "nonempty_text_line_records": totals["mapped_lines"] - totals["empty_lines"],
        "file_reports": file_reports,
        "line_manifest": manifest,
        "interpretation": (
            "Exact source-file/one-indexed-line binding and raw-line SHA-256; literal IOC substring checks are diagnostic only. "
            "A line match does not establish independent benign labels or detector effectiveness."
        ),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive-output', type=Path, default=None, help='optional local path for the verified archive; do not upload this file')
    parser.add_argument('--skip-appendix', action='store_true', help='skip the small appendix PDF when only archive lineage metadata is needed')
    args = parser.parse_args()
    metadata = json.loads(read_url(RECORD_API, 2_000_000))
    if metadata.get("id") != RECORD_ID:
        raise AuditError("Zenodo API returned an unexpected record ID")
    entries = get_file_entries(metadata)
    by_name = {item.get("key"): item for item in entries if isinstance(item, dict)}
    required_files = set(EXPECTED) - ({"Artifact Appendix.pdf"} if args.skip_appendix else set())
    if required_files - set(by_name):
        raise AuditError("latest pinned record is missing one or more expected files")

    downloaded: dict[str, bytes] = {}
    file_reports: dict[str, dict[str, Any]] = {}
    for name, expected in EXPECTED.items():
        if args.skip_appendix and name == "Artifact Appendix.pdf":
            continue
        item = by_name[name]
        declared_size = int(item.get("size", -1))
        checksum = str(item.get("checksum", "")).lower().removeprefix("md5:")
        if declared_size != expected["size"] or checksum != expected["md5"]:
            raise AuditError(f"publisher metadata changed for {name}; review and repin explicitly")
        url = (item.get("links") or {}).get("self") or (item.get("links") or {}).get("download")
        if not url:
            raise AuditError(f"missing publisher download URL for {name}")
        payload = read_url(url, expected["max_bytes"])
        if len(payload) != declared_size:
            raise AuditError(f"size mismatch for {name}: {len(payload)} != {declared_size}")
        md5 = hashlib.md5(payload, usedforsecurity=False).hexdigest()
        if md5 != expected["md5"]:
            raise AuditError(f"publisher MD5 mismatch for {name}: {md5}")
        downloaded[name] = payload
        file_reports[name] = {
            "size": len(payload),
            "publisher_md5": md5,
            "sha256": hashlib.sha256(payload).hexdigest(),
        }

    zip_bytes = downloaded["SynthChain-CCS26-AE.zip"]
    if args.archive_output is not None:
        args.archive_output.parent.mkdir(parents=True, exist_ok=True)
        args.archive_output.write_bytes(zip_bytes)
        print(f"Verified raw archive retained locally for bounded lineage audit: {args.archive_output}")
    members: list[dict[str, Any]] = []
    case_evidence: list[dict[str, Any]] = []
    text_summaries: list[dict[str, Any]] = []
    candidate_reduction_summary: dict[str, Any] | None = None
    source_materials: dict[str, str] = {}
    ioc_ground_truth_summary: dict[str, Any] | None = None
    ioc_ground_truth_payload: Any | None = None
    ioc_line_manifest: dict[str, Any] | None = None
    total_uncompressed = 0
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise AuditError("ZIP member count exceeds configured limit")
        seen: set[str] = set()
        for info in infos:
            if info.filename in seen:
                raise AuditError(f"duplicate ZIP member: {info.filename}")
            seen.add(info.filename)
            if not safe_path(info.filename):
                raise AuditError(f"unsafe ZIP member path: {info.filename}")
            if info.flag_bits & 0x1:
                raise AuditError(f"encrypted ZIP member: {info.filename}")
            if info.is_dir():
                members.append({"path": info.filename, "directory": True})
                continue
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_UNCOMPRESSED:
                raise AuditError("ZIP uncompressed size exceeds configured limit")
            if info.file_size and info.compress_size == 0:
                raise AuditError(f"invalid compressed size: {info.filename}")
            if info.compress_size and info.file_size / info.compress_size > 500:
                raise AuditError(f"suspicious compression ratio: {info.filename}")
            digest = hashlib.sha256()
            actual = 0
            with archive.open(info) as stream:
                while chunk := stream.read(CHUNK):
                    actual += len(chunk)
                    if actual > info.file_size:
                        raise AuditError(f"member expanded beyond declared size: {info.filename}")
                    digest.update(chunk)
            if actual != info.file_size:
                raise AuditError(f"member size mismatch: {info.filename}")
            members.append({
                "path": info.filename,
                "directory": False,
                "size": actual,
                "compressed_size": info.compress_size,
                "sha256": digest.hexdigest(),
            })
            suffix = PurePosixPath(info.filename).suffix.lower()
            if "/ana/case_evidence/" in info.filename and suffix == ".csv":
                with archive.open(info) as raw:
                    stream = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="")
                    reader = csv.DictReader(stream)
                    columns = reader.fieldnames or []
                    rows = 0
                    steps: dict[str, int] = {}
                    sources: dict[str, int] = {}
                    source_files: dict[str, int] = {}
                    missing = {key: 0 for key in ("ts", "step", "source", "source_file")}
                    for row in reader:
                        rows += 1
                        for key in missing:
                            if key in columns and not (row.get(key) or "").strip():
                                missing[key] += 1
                        step, source = (row.get("step") or "").strip(), (row.get("source") or "").strip()
                        if step:
                            steps[step] = steps.get(step, 0) + 1
                        if source:
                            sources[source] = sources.get(source, 0) + 1
                        source_file = (row.get("source_file") or "").strip()
                        if source_file:
                            source_files[source_file] = source_files.get(source_file, 0) + 1
                case_evidence.append({
                    "path": info.filename,
                    "rows": rows,
                    "columns": columns,
                    "step_counts": dict(sorted(steps.items())),
                    "source_counts": dict(sorted(sources.items())),
                    "source_file_counts": dict(sorted(source_files.items())),
                    "missing_counts": missing,
                    "annotation_interpretation": "publisher-provided event-step evidence; not independently re-adjudicated by Chain2Wire",
                })
            if info.filename.endswith("/iocs/ioc_ground_truth.json"):
                with archive.open(info) as raw:
                    ioc_ground_truth_payload = json.loads(raw.read(2_000_001))
                ioc_ground_truth_summary = summarize_ioc_ground_truth(ioc_ground_truth_payload)
            if info.filename.endswith("/ana/candidate_reduction/candidate_windows.csv"):
                with archive.open(info) as raw:
                    stream = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="")
                    reader = csv.DictReader(stream)
                    columns = reader.fieldnames or []
                    rows = 0
                    counts: dict[str, dict[str, int]] = {
                        key: {} for key in ("scenario", "setting", "label", "join_reason")
                    }
                    unique_windows: set[tuple[str, str, str, str]] = set()
                    for row in reader:
                        rows += 1
                        for key in counts:
                            value = (row.get(key) or "").strip()
                            if value:
                                counts[key][value] = counts[key].get(value, 0) + 1
                        unique_windows.add((
                            (row.get("scenario") or "").strip(),
                            (row.get("setting") or "").strip(),
                            (row.get("label") or "").strip(),
                            (row.get("window_start") or "").strip(),
                        ))
                candidate_reduction_summary = {
                    "path": info.filename,
                    "rows": rows,
                    "columns": columns,
                    "value_counts": {key: dict(sorted(value.items())) for key, value in counts.items()},
                    "unique_scenario_setting_label_windows": len(unique_windows),
                    "interpretation": "publisher candidate-volume proxy; labels derive from scenario attack intervals, not an independent benign cohort",
                }
            review_suffixes = {
                "/LICENSE", "/artifact/CLAIMS.md", "/artifact/DATA.md",
                "/artifact/SECURITY.md", "/artifact/README.md",
                "/README.md", "/ana/labeling/rules.py", "/ana/labeling/tagger.py",
                "/ana/recons/event_graph.py", "/ana/recons/chain_builder.py",
                "/ana/scenarios.py", "/ana/analysis/benign_fp_eval.py",
                "/ana/analysis/missing_step_audit.py", "/ana/analysis/candidate_reduction.py",
                "/ana/analysis/metrics.py", "/ana/analysis/coverage.py",
                "/ana/analysis/negative_chains.py",
                "/artifact/scripts/smoke_test.py", "/artifact/scripts/reproduce_report.py",
                "/artifact/scripts/verify_results.py", "/artifact/scripts/reproduce_full.py",
                "/artifact/scripts/check_release.py", "/artifact/expected/paper_claims.json",
                "/Makefile", "/requirements-artifact.txt",
            }
            if actual <= 100_000 and any(info.filename.endswith(path) for path in review_suffixes):
                with archive.open(info) as raw:
                    source_materials[info.filename] = raw.read(100_001).decode("utf-8-sig", errors="replace")
            if actual <= 2_000_000 and suffix in {".md", ".txt", ".csv"}:
                with archive.open(info) as raw:
                    text = raw.read(2_000_001).decode("utf-8-sig", errors="replace")
                if len(text.encode("utf-8")) <= 2_000_000:
                    item: dict[str, Any] = {"path": info.filename, "kind": suffix[1:]}
                    if suffix == ".md" and PurePosixPath(info.filename).name.lower() == "readme.md":
                        item["preview"] = text[:12_000]
                    elif suffix == ".csv":
                        reader = csv.DictReader(io.StringIO(text))
                        item["columns"] = reader.fieldnames or []
                    text_summaries.append(item)
        if ioc_ground_truth_payload is None:
            raise AuditError("archive is missing ioc_ground_truth.json")
        ioc_line_manifest = build_ioc_line_manifest(ioc_ground_truth_payload, archive, members)

    if args.skip_appendix:
        appendix_pages = 0
        appendix_text = ""
    else:
        from pypdf import PdfReader
        pdf = PdfReader(io.BytesIO(downloaded["Artifact Appendix.pdf"]))
        appendix_pages = len(pdf.pages)
        appendix_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    latest_link = (metadata.get("links") or {}).get("latest")
    for evidence in case_evidence:
        resolutions = []
        for source_path, row_count in sorted(evidence.get("source_file_counts", {}).items()):
            candidates = resolve_source_file_member(source_path, members)
            resolutions.append({
                "source_path": source_path,
                "rows": row_count,
                "status": "unique_member" if len(candidates) == 1 else "ambiguous" if candidates else "missing",
                "member_paths": candidates,
            })
        evidence["source_file_member_resolution"] = resolutions
        evidence["source_file_resolution_totals"] = {
            "source_rows": sum(item["rows"] for item in resolutions),
            "uniquely_mapped_rows": sum(item["rows"] for item in resolutions if item["status"] == "unique_member"),
            "ambiguous_rows": sum(item["rows"] for item in resolutions if item["status"] == "ambiguous"),
            "unmapped_rows": sum(item["rows"] for item in resolutions if item["status"] == "missing"),
        }
    report = {
        "record_id": RECORD_ID,
        "doi": metadata.get("doi"),
        "conceptdoi": metadata.get("conceptdoi"),
        "title": (metadata.get("metadata") or {}).get("title"),
        "publication_date": (metadata.get("metadata") or {}).get("publication_date"),
        "license": (metadata.get("metadata") or {}).get("license"),
        "latest_link": latest_link,
        "files": file_reports,
        "zip_member_count": len(members),
        "zip_uncompressed_bytes": total_uncompressed,
        "members": members,
        "case_evidence_summaries": case_evidence,
        "ioc_ground_truth_summary": ioc_ground_truth_summary,
        "ioc_line_manifest": ioc_line_manifest,
        "candidate_reduction_summary": candidate_reduction_summary,
        "text_summaries": text_summaries,
        "source_materials": source_materials,
        "appendix_pages": appendix_pages,
        "appendix_status": "SKIPPED_FOR_LINEAGE_ONLY" if args.skip_appendix else "VERIFIED_AND_EXTRACTED",
        "appendix_text": appendix_text[:200_000],
        "admission_decision": "NOT_ADMITTED",
        "reason": "Latest-record acquisition and schema inspection do not replace per-file rights, annotation lineage, independent negative labels, scenario-group feasibility and reviewer adjudication.",
    }
    with open("synthchain-latest-release-audit.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({key: value for key, value in report.items() if key not in {"members", "text_summaries", "appendix_text"}}, indent=2))
    print("\n--- APPENDIX TEXT PREVIEW ---\n")
    print(appendix_text[:12000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())