"""Profile a bounded OpTC JSONL subset without assigning attack labels.

This tool is a metadata/schema and known-errata profiler only. It does not
establish ground truth, validate the semantic correctness of a join, or infer
malicious/benign outcomes. Input files must be JSON Lines (one JSON object per
line); gzip-compressed JSONL is supported.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, BinaryIO, Iterable

MAX_LINE_BYTES = 1_048_576
MAX_FILE_BYTES = 512 * 1024 * 1024
MISSING_SENTINELS = {"-1", "0", "00000000-0000-0000-0000-000000000000"}
BRIDGE_KEYS = {"broid"}
BRO_CANDIDATE_KEYS = ("uid", "id", "flowid", "broid")
HASH_KEYS = {"hash", "sha1", "sha256", "sha512", "md5", "filehash", "executablehash", "modulehash"}
PATH_KEYS = {"path", "filepath", "filename", "fullpath", "devicepath", "imagepath"}
PROCESS_OBJECT_VALUES = {"process", "processobject"}
MODULE_OBJECT_VALUES = {"module", "moduleobject"}


def _norm_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).casefold())


def _scalar(value: Any) -> str | None:
    if value is None or isinstance(value, (dict, list, bool)):
        return None
    return str(value).strip()


def _walk_items(value: Any, depth: int = 0) -> Iterable[tuple[str, Any]]:
    """Yield normalized keys recursively, with a defensive nesting bound."""
    if depth > 5:
        return
    if isinstance(value, dict):
        for key, child in value.items():
            yield _norm_key(key), child
            if isinstance(child, (dict, list)):
                yield from _walk_items(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            if isinstance(child, (dict, list)):
                yield from _walk_items(child, depth + 1)


def _values(record: dict[str, Any], keys: set[str]) -> list[str]:
    result: list[str] = []
    for key, value in _walk_items(record):
        if key in keys:
            text = _scalar(value)
            if text:
                result.append(text)
    return result


def _first_value(record: dict[str, Any], keys: set[str]) -> str | None:
    found = _values(record, keys)
    return found[0] if found else None


def _open_binary(path: Path) -> BinaryIO:
    """Open raw or gzip input without an unbounded text/decompression read."""
    if path.name.casefold().endswith(".gz"):
        return gzip.open(path, "rb")
    return path.open("rb")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iter_jsonl(
    path: Path,
    max_uncompressed_bytes: int,
) -> Iterable[tuple[int, dict[str, Any], int]]:
    """Stream bounded JSONL records, enforcing a cap on decompressed bytes too."""
    with _open_binary(path) as stream:
        line_number = 0
        bytes_read = 0
        while True:
            remaining = max_uncompressed_bytes - bytes_read
            # Read at most one byte past the remaining budget so a gzip bomb
            # cannot expand without bound before the limit is detected.
            read_size = min(MAX_LINE_BYTES + 2, remaining + 1)
            line = stream.readline(read_size)
            if not line:
                break
            line_number += 1
            line_bytes = len(line)
            if bytes_read + line_bytes > max_uncompressed_bytes:
                raise ValueError(
                    f"{path.name}: uncompressed input exceeds "
                    f"max_uncompressed_bytes_per_file={max_uncompressed_bytes}"
                )
            if line_bytes > MAX_LINE_BYTES:
                raise ValueError(
                    f"{path.name}:{line_number}: record exceeds {MAX_LINE_BYTES} bytes; "
                    "pre-slice the dataset or use a bounded export"
                )
            bytes_read += line_bytes
            try:
                decoded = line.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise ValueError(
                    f"{path.name}:{line_number}: input is not valid UTF-8"
                ) from exc
            if not decoded.strip():
                continue
            try:
                item = json.loads(decoded)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{path.name}:{line_number}: expected one JSON object per line "
                    "(JSONL/NDJSON); arrays and pretty-printed JSON are not supported"
                ) from exc
            if not isinstance(item, dict):
                raise ValueError(f"{path.name}:{line_number}: each JSONL record must be an object")
            yield line_number, item, line_bytes


def _file_manifest(path: Path, max_file_bytes: int) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"input file does not exist: {path}")
    file_size = path.stat().st_size
    if file_size > max_file_bytes:
        raise ValueError(
            f"{path.name}: file size {file_size} exceeds max_file_bytes={max_file_bytes}; "
            "choose a smaller complete subset or lower the source export size"
        )
    return {
        "name": path.name,
        "bytes": file_size,
        "sha256_raw_file": _sha256(path),
        "compression": "gzip" if path.name.casefold().endswith(".gz") else "none",
        "format": "jsonl",
    }


def profile_group(
    paths: list[Path],
    max_records_per_file: int,
    *,
    group_label: str,
    max_file_bytes: int,
    max_uncompressed_bytes_per_file: int,
) -> tuple[dict[str, Any], list[str], set[str], dict[str, set[str]]]:
    files: list[dict[str, Any]] = []
    top_keys: Counter[str] = Counter()
    nested_keys: Counter[str] = Counter()
    actions: Counter[str] = Counter()
    object_types: Counter[str] = Counter()
    timestamp_keys: Counter[str] = Counter()
    event_ids: set[str] = set()
    duplicate_event_ids = 0
    process_objects: set[tuple[str, str]] = set()
    duplicate_process_objects = 0
    pid_sentinels: Counter[str] = Counter()
    path_styles: Counter[str] = Counter()
    bridge_ids: set[str] = set()
    bro_candidate_values: dict[str, set[str]] = {key: set() for key in BRO_CANDIDATE_KEYS}
    bridge_records = 0
    bridge_missing = 0
    module_loads = 0
    module_load_missing_hash = 0
    flow_open_events = 0
    flow_open_invalid_acuity = 0
    records_total = 0
    warnings: list[str] = []

    for path in paths:
        file_info = _file_manifest(path, max_file_bytes)
        file_count = 0
        truncated = False
        uncompressed_bytes_read = 0
        for line_number, record, line_bytes in _iter_jsonl(
            path, max_uncompressed_bytes_per_file
        ):
            uncompressed_bytes_read += line_bytes
            if file_count >= max_records_per_file:
                truncated = True
                break
            file_count += 1
            records_total += 1

            for key in record:
                top_keys[_norm_key(key)] += 1
            for key, value in _walk_items(record):
                nested_keys[key] += 1
            for key, _ in _walk_items(record):
                if key in {"timestamp", "timestampms", "ts", "time", "datetime"}:
                    timestamp_keys[key] += 1

            action_values = _values(record, {"action", "eventaction", "type", "eventtype", "name"})
            object_values = _values(record, {"object", "objecttype", "objectclass"})
            action_norm = " ".join(action_values).casefold()
            object_norm = " ".join(object_values).casefold()
            if action_values:
                actions[_norm_key(action_values[0])] += 1
            if object_values:
                object_types[_norm_key(object_values[0])] += 1

            event_id = _first_value(record, {"id", "eventid", "eventuuid"})
            if event_id:
                if event_id in event_ids:
                    duplicate_event_ids += 1
                event_ids.add(event_id)

            host = _first_value(record, {"hostname", "host", "devicename"})
            object_id = _first_value(record, {"objectid", "objectuuid"})
            if any(token in object_norm for token in PROCESS_OBJECT_VALUES) and host and object_id:
                pair = (host.casefold(), object_id.casefold())
                if pair in process_objects:
                    duplicate_process_objects += 1
                process_objects.add(pair)

            for key, value in _walk_items(record):
                if key in {"pid", "tid", "ppid", "processid", "threadid", "parentprocessid"}:
                    scalar = _scalar(value)
                    if scalar is not None and scalar.casefold() in MISSING_SENTINELS:
                        pid_sentinels[key] += 1
                if key in {"objectid", "processuuid", "objectuuid"}:
                    scalar = _scalar(value)
                    if scalar is not None and scalar.casefold() in MISSING_SENTINELS:
                        pid_sentinels["zero_or_missing_process_uuid"] += 1

            is_module_load = (
                ("module" in action_norm and "load" in action_norm)
                or any(token in object_norm for token in MODULE_OBJECT_VALUES)
                and ("load" in action_norm or "load" in object_norm)
            )
            if is_module_load:
                module_loads += 1
                if not any(value.casefold() not in {"", "none", "null"} for value in _values(record, HASH_KEYS)):
                    module_load_missing_hash += 1

            is_flow_open = "flow-open" in action_norm or "flow_open" in action_norm or "flowopen" in _norm_key(action_norm)
            if is_flow_open:
                flow_open_events += 1
                acuity_values = _values(record, {"acuitylevel"})
                acuity = acuity_values[0] if acuity_values else None
                if acuity is None:
                    flow_open_invalid_acuity += 1
                else:
                    try:
                        numeric_acuity = int(float(acuity))
                    except ValueError:
                        numeric_acuity = -1
                    if numeric_acuity < 1 or numeric_acuity > 5:
                        flow_open_invalid_acuity += 1

            for key, value in _walk_items(record):
                if key in PATH_KEYS:
                    scalar = _scalar(value)
                    if scalar:
                        if re.match(r"^[A-Za-z]:[\\/]", scalar):
                            path_styles["windows_drive"] += 1
                        if "/device/harddisk" in scalar.casefold().replace("\\", "/"):
                            path_styles["device_harddisk"] += 1

            if group_label == "ecar_bro":
                bridge_records += 1
                bridge_id = _first_value(record, BRIDGE_KEYS)
                if bridge_id:
                    bridge_ids.add(bridge_id)
                else:
                    bridge_missing += 1
            elif group_label == "bro":
                # Collect candidate values during the bounded pass; do not rescan
                # the whole input after reaching max_records_per_file.
                for candidate in BRO_CANDIDATE_KEYS:
                    bro_candidate_values[candidate].update(_values(record, {candidate}))

        file_info["records_profiled"] = file_count
        file_info["uncompressed_bytes_read"] = uncompressed_bytes_read
        file_info["truncated_at_limit"] = truncated
        if truncated:
            warnings.append(
                f"{path.name}: profiling stopped at max_records_per_file={max_records_per_file}"
            )
        files.append(file_info)

    summary = {
        "files": files,
        "records_profiled": records_total,
        "top_level_key_occurrences": dict(top_keys.most_common()),
        "nested_key_occurrences": dict(nested_keys.most_common()),
        "action_occurrences": dict(actions.most_common()),
        "object_type_occurrences": dict(object_types.most_common()),
        "timestamp_key_occurrences": dict(timestamp_keys.most_common()),
        "duplicate_event_id_occurrences_after_first": duplicate_event_ids,
        "duplicate_process_object_occurrences_after_first": duplicate_process_objects,
        "process_identifier_sentinels": dict(pid_sentinels),
        "module_load_events": module_loads,
        "module_loads_missing_hash": module_load_missing_hash,
        "flow_open_events": flow_open_events,
        "flow_open_invalid_or_missing_acuity": flow_open_invalid_acuity,
        "path_style_occurrences": dict(path_styles),
        "bridge_records": bridge_records,
        "bridge_records_missing_bro_id": bridge_missing,
        "distinct_bro_ids": len(bridge_ids),
    }
    return summary, warnings, bridge_ids, bro_candidate_values


def profile_dataset(
    ecar_paths: list[Path],
    ecar_bro_paths: list[Path],
    bro_paths: list[Path],
    max_records_per_file: int = 250_000,
    max_file_bytes: int = MAX_FILE_BYTES,
    max_uncompressed_bytes_per_file: int = MAX_FILE_BYTES,
) -> dict[str, Any]:
    if max_records_per_file < 1:
        raise ValueError("max_records_per_file must be at least 1")
    if max_file_bytes < 1:
        raise ValueError("max_file_bytes must be at least 1")
    if max_uncompressed_bytes_per_file < 1:
        raise ValueError("max_uncompressed_bytes_per_file must be at least 1")

    all_warnings: list[str] = []
    groups: dict[str, Any] = {}
    bridge_ids: set[str] = set()
    bro_candidate_values: dict[str, set[str]] = {}

    for label, paths in (("ecar", ecar_paths), ("ecar_bro", ecar_bro_paths), ("bro", bro_paths)):
        if not paths:
            groups[label] = {"files": [], "records_profiled": 0}
            continue
        summary, warnings, ids, candidate_values = profile_group(
            paths,
            max_records_per_file,
            group_label=label,
            max_file_bytes=max_file_bytes,
            max_uncompressed_bytes_per_file=max_uncompressed_bytes_per_file,
        )
        groups[label] = summary
        all_warnings.extend(warnings)
        if label == "ecar_bro":
            bridge_ids = ids
        elif label == "bro":
            bro_candidate_values = candidate_values

    bro_match_summary: dict[str, Any] = {}
    if bridge_ids and bro_paths:
        for candidate in BRO_CANDIDATE_KEYS:
            candidate_values = bro_candidate_values.get(candidate, set())
            matches = bridge_ids & candidate_values
            bro_match_summary[candidate] = {
                "distinct_bro_values": len(candidate_values),
                "distinct_bridge_ids": len(bridge_ids),
                "distinct_exact_string_matches": len(matches),
                "bridge_id_match_fraction": round(len(matches) / len(bridge_ids), 6) if bridge_ids else None,
                "semantic_join_validated": False,
            }
        if not any(v["distinct_exact_string_matches"] for v in bro_match_summary.values()):
            all_warnings.append("No exact candidate field overlap was found between ecar-bro IDs and BRO records.")
    elif not ecar_bro_paths:
        all_warnings.append("No ecar-bro files were supplied; endpoint/network bridge coverage was not profiled.")
    elif not bro_paths:
        all_warnings.append("No BRO files were supplied; candidate bridge IDs could not be compared.")

    if groups["ecar"]["records_profiled"] == 0:
        all_warnings.append("No eCAR records were profiled.")
    if groups["ecar_bro"].get("records_profiled", 0) and not bridge_ids:
        all_warnings.append("eCAR-BRO records were found but no recognized bro-id field was detected.")

    return {
        "profile_type": "optc_metadata_and_errata_profile_only",
        "ground_truth_admitted": False,
        "attack_or_benign_labels_assigned": False,
        "semantic_joins_validated": False,
        "limits": {
            "max_records_per_file": max_records_per_file,
            "supported_input": "JSONL/NDJSON; gzip supported by .gz suffix",
            "max_record_line_bytes": MAX_LINE_BYTES,
            "max_file_bytes": max_file_bytes,
            "max_uncompressed_bytes_per_file": max_uncompressed_bytes_per_file,
            "candidate_bro_fields_checked": list(BRO_CANDIDATE_KEYS),
            "note": "Exact string overlap is diagnostic only; inspect source schema and the OpTC ground-truth PDF before accepting any join or label.",
        },
        "groups": groups,
        "candidate_bro_id_overlap": bro_match_summary,
        "warnings": all_warnings,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Profile a bounded OpTC JSONL subset; does not assign security labels."
    )
    parser.add_argument("--ecar", action="append", required=True, help="eCAR JSONL/JSONL.gz file; repeat for more files")
    parser.add_argument("--ecar-bro", action="append", default=[], help="eCAR-BRO bridge JSONL/JSONL.gz file; repeat as needed")
    parser.add_argument("--bro", action="append", default=[], help="BRO JSONL/JSONL.gz file; repeat as needed")
    parser.add_argument("--max-records-per-file", type=int, default=250_000)
    parser.add_argument("--max-file-bytes", type=int, default=MAX_FILE_BYTES)
    parser.add_argument(
        "--max-uncompressed-bytes-per-file",
        type=int,
        default=MAX_FILE_BYTES,
        help="maximum decompressed bytes read from each input file",
    )
    parser.add_argument("--output", default="-", help="JSON report path, or '-' for stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.max_records_per_file < 1:
        print("--max-records-per-file must be at least 1", file=sys.stderr)
        return 2
    if args.max_file_bytes < 1:
        print("--max-file-bytes must be at least 1", file=sys.stderr)
        return 2
    if args.max_uncompressed_bytes_per_file < 1:
        print("--max-uncompressed-bytes-per-file must be at least 1", file=sys.stderr)
        return 2
    try:
        report = profile_dataset(
            [Path(p) for p in args.ecar],
            [Path(p) for p in args.ecar_bro],
            [Path(p) for p in args.bro],
            max_records_per_file=args.max_records_per_file,
            max_file_bytes=args.max_file_bytes,
            max_uncompressed_bytes_per_file=args.max_uncompressed_bytes_per_file,
        )
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"OpTC profile failed: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output == "-":
        print(rendered, end="")
    else:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
