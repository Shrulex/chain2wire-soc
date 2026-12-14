"""Profile selected OpTC JSONL members directly from an uncompressed TAR.

Selected regular-file members are streamed without filesystem extraction.
This is a bounded schema/errata profiler only; it does not assign labels,
validate semantic joins, or establish ground truth.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path
from typing import Any, BinaryIO

from eval.optc_profiler import (
    MAX_LINE_BYTES, BRO_CANDIDATE_KEYS, HASH_KEYS, MISSING_SENTINELS,
    MODULE_OBJECT_VALUES, PATH_KEYS, PROCESS_OBJECT_VALUES,
    _first_value, _norm_key, _scalar, _values, _walk_items,
)
from eval.optc_tar_inventory import (
    DEFAULT_MAX_ARCHIVE_BYTES, DEFAULT_MAX_MEMBERS,
    _unsafe_path_reason, inventory_archive,
)

DEFAULT_MAX_MEMBER_BYTES = 512 * 1024 * 1024
DEFAULT_MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024
DEFAULT_MAX_TOTAL_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
MAX_SELECTED_MEMBERS = 64


def _new_group() -> dict[str, Any]:
    return {
        "files": [], "records_profiled": 0, "top_keys": Counter(),
        "nested_keys": Counter(), "actions": Counter(), "object_types": Counter(),
        "timestamp_keys": Counter(), "event_ids": set(), "duplicate_event_ids": 0,
        "process_objects": set(), "duplicate_process_objects": 0,
        "pid_sentinels": Counter(), "path_styles": Counter(),
        "module_loads": 0, "module_loads_missing_hash": 0,
        "flow_open_events": 0, "flow_open_invalid_acuity": 0,
        "bridge_ids": set(), "bridge_records": 0, "bridge_missing": 0,
        "bro_candidate_values": {key: set() for key in BRO_CANDIDATE_KEYS},
    }


def _profile_record(record: dict[str, Any], state: dict[str, Any], group: str) -> None:
    for key in record:
        state["top_keys"][_norm_key(key)] += 1
    for key, _value in _walk_items(record):
        state["nested_keys"][key] += 1
        if key in {"timestamp", "timestampms", "ts", "time", "datetime"}:
            state["timestamp_keys"][key] += 1

    action_values = _values(record, {"action", "eventaction", "type", "eventtype", "name"})
    object_values = _values(record, {"object", "objecttype", "objectclass"})
    action_norm = " ".join(action_values).casefold()
    object_norm = " ".join(object_values).casefold()
    if action_values:
        state["actions"][_norm_key(action_values[0])] += 1
    if object_values:
        state["object_types"][_norm_key(object_values[0])] += 1

    event_id = _first_value(record, {"id", "eventid", "eventuuid"})
    if event_id:
        if event_id in state["event_ids"]:
            state["duplicate_event_ids"] += 1
        state["event_ids"].add(event_id)

    host = _first_value(record, {"hostname", "host", "devicename"})
    object_id = _first_value(record, {"objectid", "objectuuid"})
    if any(token in object_norm for token in PROCESS_OBJECT_VALUES) and host and object_id:
        pair = (host.casefold(), object_id.casefold())
        if pair in state["process_objects"]:
            state["duplicate_process_objects"] += 1
        state["process_objects"].add(pair)

    for key, value in _walk_items(record):
        if key in {"pid", "tid", "ppid", "processid", "threadid", "parentprocessid"}:
            scalar = _scalar(value)
            if scalar is not None and scalar.casefold() in MISSING_SENTINELS:
                state["pid_sentinels"][key] += 1
        if key in {"objectid", "processuuid", "objectuuid"}:
            scalar = _scalar(value)
            if scalar is not None and scalar.casefold() in MISSING_SENTINELS:
                state["pid_sentinels"]["zero_or_missing_process_uuid"] += 1

    is_module_load = (
        ("module" in action_norm and "load" in action_norm)
        or (
            any(token in object_norm for token in MODULE_OBJECT_VALUES)
            and ("load" in action_norm or "load" in object_norm)
        )
    )
    if is_module_load:
        state["module_loads"] += 1
        hashes = _values(record, HASH_KEYS)
        if not any(value.casefold() not in {"", "none", "null"} for value in hashes):
            state["module_loads_missing_hash"] += 1

    is_flow_open = (
        "flow-open" in action_norm or "flow_open" in action_norm
        or "flowopen" in _norm_key(action_norm)
    )
    if is_flow_open:
        state["flow_open_events"] += 1
        acuity_values = _values(record, {"acuitylevel"})
        acuity = acuity_values[0] if acuity_values else None
        try:
            numeric_acuity = int(float(acuity)) if acuity is not None else -1
        except (TypeError, ValueError):
            numeric_acuity = -1
        if numeric_acuity < 1 or numeric_acuity > 5:
            state["flow_open_invalid_acuity"] += 1

    for key, value in _walk_items(record):
        if key in PATH_KEYS:
            scalar = _scalar(value)
            if scalar:
                normalized = scalar.replace("\\", "/").casefold()
                if len(scalar) >= 3 and scalar[1:3] in {":\\", ":/"}:
                    state["path_styles"]["windows_drive"] += 1
                if "/device/harddisk" in normalized:
                    state["path_styles"]["device_harddisk"] += 1

    if group == "ecar_bro":
        state["bridge_records"] += 1
        bridge_id = _first_value(record, {"broid"})
        if bridge_id:
            state["bridge_ids"].add(bridge_id)
        else:
            state["bridge_missing"] += 1
    elif group == "bro":
        for candidate in BRO_CANDIDATE_KEYS:
            state["bro_candidate_values"][candidate].update(_values(record, {candidate}))


def _bounded_lines(
    stream: BinaryIO, *, member_name: str, max_uncompressed_bytes: int
):
    consumed = 0
    while True:
        remaining = max_uncompressed_bytes - consumed
        read_size = min(MAX_LINE_BYTES + 2, remaining + 1)
        line = stream.readline(read_size)
        if not line:
            return
        if consumed + len(line) > max_uncompressed_bytes:
            raise ValueError(
                f"{member_name}: uncompressed member exceeds "
                f"max_uncompressed_bytes_per_member={max_uncompressed_bytes}"
            )
        if len(line) > MAX_LINE_BYTES:
            raise ValueError(
                f"{member_name}: record exceeds {MAX_LINE_BYTES} bytes"
            )
        consumed += len(line)
        yield line, consumed


def _profile_member(
    archive: tarfile.TarFile, member: tarfile.TarInfo,
    state: dict[str, Any], group: str, *,
    max_records: int, max_uncompressed_bytes: int,
) -> dict[str, Any]:
    raw_stream = archive.extractfile(member)
    if raw_stream is None:
        raise ValueError(f"{member.name}: could not open selected regular file")
    digest = hashlib.sha256()
    record_count = 0
    truncated = False
    bytes_read = 0
    compressed = member.name.casefold().endswith(".gz")
    try:
        decoded = gzip.GzipFile(fileobj=raw_stream, mode="rb") if compressed else raw_stream
        try:
            for line, bytes_read in _bounded_lines(
                decoded, member_name=member.name,
                max_uncompressed_bytes=max_uncompressed_bytes,
            ):
                digest.update(line)
                if not line.strip():
                    continue
                if record_count >= max_records:
                    truncated = True
                    break
                try:
                    record = json.loads(line.decode("utf-8", errors="strict"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValueError(
                        f"{member.name}: expected UTF-8 JSONL object at record {record_count + 1}"
                    ) from exc
                if not isinstance(record, dict):
                    raise ValueError(f"{member.name}: every JSONL record must be an object")
                record_count += 1
                state["records_profiled"] += 1
                _profile_record(record, state, group)
        finally:
            if compressed:
                decoded.close()
    except (OSError, EOFError, gzip.BadGzipFile) as exc:
        raise ValueError(
            f"{member.name}: compressed member read failed: {type(exc).__name__}"
        ) from exc
    finally:
        raw_stream.close()
    return {
        "member": member.name,
        "declared_member_bytes": member.size,
        "compression": "gzip" if compressed else "none",
        "records_profiled": record_count,
        "uncompressed_bytes_read": bytes_read,
        "profiled_prefix_sha256": digest.hexdigest(),
        "content_complete": not truncated,
        "truncated_at_record_limit": truncated,
    }


def _render_group(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "files": state["files"],
        "records_profiled": state["records_profiled"],
        "top_level_key_occurrences": dict(state["top_keys"].most_common()),
        "nested_key_occurrences": dict(state["nested_keys"].most_common()),
        "action_occurrences": dict(state["actions"].most_common()),
        "object_type_occurrences": dict(state["object_types"].most_common()),
        "timestamp_key_occurrences": dict(state["timestamp_keys"].most_common()),
        "duplicate_event_id_occurrences_after_first": state["duplicate_event_ids"],
        "duplicate_process_object_occurrences_after_first": state["duplicate_process_objects"],
        "process_identifier_sentinels": dict(state["pid_sentinels"]),
        "module_load_events": state["module_loads"],
        "module_loads_missing_hash": state["module_loads_missing_hash"],
        "flow_open_events": state["flow_open_events"],
        "flow_open_invalid_or_missing_acuity": state["flow_open_invalid_acuity"],
        "path_style_occurrences": dict(state["path_styles"]),
        "bridge_records": state["bridge_records"],
        "bridge_records_missing_bro_id": state["bridge_missing"],
        "distinct_bro_ids": len(state["bridge_ids"]),
    }


def profile_archive_members(
    archive_path: str | Path, *, ecar_members: list[str],
    ecar_bro_members: list[str] | None = None,
    bro_members: list[str] | None = None,
    max_archive_bytes: int = DEFAULT_MAX_ARCHIVE_BYTES,
    max_members: int = DEFAULT_MAX_MEMBERS,
    max_member_bytes: int = DEFAULT_MAX_MEMBER_BYTES,
    max_records_per_member: int = 250_000,
    max_uncompressed_bytes_per_member: int = DEFAULT_MAX_UNCOMPRESSED_BYTES,
    max_total_uncompressed_bytes: int = DEFAULT_MAX_TOTAL_UNCOMPRESSED_BYTES,
) -> dict[str, Any]:
    if not ecar_members:
        raise ValueError("at least one eCAR member is required")
    for name, value in (
        ("max_member_bytes", max_member_bytes),
        ("max_records_per_member", max_records_per_member),
        ("max_uncompressed_bytes_per_member", max_uncompressed_bytes_per_member),
        ("max_total_uncompressed_bytes", max_total_uncompressed_bytes),
    ):
        if isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be at least 1")

    path = Path(archive_path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("archive path must be a non-symlink regular file")
    inventory = inventory_archive(path, max_archive_bytes=max_archive_bytes, max_members=max_members)
    if not inventory["inventory_complete"]:
        raise ValueError("TAR inventory is incomplete; review before increasing max_members")

    selected = {
        "ecar": list(ecar_members),
        "ecar_bro": list(ecar_bro_members or []),
        "bro": list(bro_members or []),
    }
    all_names = [name for names in selected.values() for name in names]
    if len(all_names) > MAX_SELECTED_MEMBERS:
        raise ValueError(f"at most {MAX_SELECTED_MEMBERS} selected members may be profiled")
    if len(all_names) != len(set(all_names)):
        raise ValueError("a TAR member must not be selected more than once across groups")

    before = path.stat()
    warnings: list[str] = []
    states = {name: _new_group() for name in ("ecar", "ecar_bro", "bro")}
    total_uncompressed = 0
    try:
        with tarfile.open(path, mode="r:", encoding="utf-8", errors="surrogateescape") as archive:
            members = archive.getmembers()
            normalized_names: dict[str, list[tarfile.TarInfo]] = {}
            for item in members:
                normalized = item.name.replace("\\", "/").rstrip("/").casefold()
                normalized_names.setdefault(normalized, []).append(item)
            for group, names in selected.items():
                for name in names:
                    if _unsafe_path_reason(name):
                        raise ValueError(f"unsafe TAR member path rejected: {name!r}")
                    matches = [item for item in members if item.name == name]
                    if len(matches) != 1:
                        raise ValueError(
                            f"selected member {name!r} must exist exactly once; found {len(matches)}"
                        )
                    member = matches[0]
                    collision_key = name.replace("\\", "/").rstrip("/").casefold()
                    if len(normalized_names.get(collision_key, [])) != 1:
                        raise ValueError(f"selected TAR member has duplicate/case-colliding name: {name!r}")
                    if not member.isfile():
                        raise ValueError(f"selected TAR member is not a regular file: {name!r}")
                    if member.size > max_member_bytes:
                        raise ValueError(
                            f"{name}: declared member size {member.size} exceeds max_member_bytes={max_member_bytes}"
                        )
                    if not name.casefold().endswith((".jsonl", ".ndjson", ".jsonl.gz", ".ndjson.gz")):
                        raise ValueError(f"selected TAR member is not JSONL/NDJSON: {name!r}")
                    remaining_total = max_total_uncompressed_bytes - total_uncompressed
                    if remaining_total < 1:
                        raise ValueError(
                            f"selected members exceed max_total_uncompressed_bytes={max_total_uncompressed_bytes}"
                        )
                    budget = min(max_uncompressed_bytes_per_member, remaining_total)
                    file_info = _profile_member(
                        archive, member, states[group], group,
                        max_records=max_records_per_member,
                        max_uncompressed_bytes=budget,
                    )
                    total_uncompressed += file_info["uncompressed_bytes_read"]
                    states[group]["files"].append(file_info)
                    if file_info["truncated_at_record_limit"]:
                        warnings.append(
                            f"{name}: profiling stopped at max_records_per_member={max_records_per_member}"
                        )
    except (tarfile.TarError, EOFError, OSError) as exc:
        raise ValueError(f"could not stream selected TAR members: {type(exc).__name__}") from exc

    after = path.stat()
    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
        or before.st_ino != after.st_ino
    ):
        raise RuntimeError("archive changed while profiling; discard the report and retry")

    bridge_ids = states["ecar_bro"]["bridge_ids"]
    overlap: dict[str, Any] = {}
    for candidate in BRO_CANDIDATE_KEYS:
        candidate_values = states["bro"]["bro_candidate_values"][candidate]
        matches = bridge_ids & candidate_values
        if bridge_ids or candidate_values:
            overlap[candidate] = {
                "distinct_bro_values": len(candidate_values),
                "distinct_bridge_ids": len(bridge_ids),
                "distinct_exact_string_matches": len(matches),
                "bridge_id_match_fraction": round(len(matches) / len(bridge_ids), 6) if bridge_ids else None,
                "semantic_join_validated": False,
            }

    if not selected["ecar_bro"]:
        warnings.append("No eCAR-BRO bridge members supplied; bridge coverage was not profiled.")
    elif not bridge_ids:
        warnings.append("eCAR-BRO members found but no recognized bro-id values were detected.")
    if not selected["bro"]:
        warnings.append("No BRO members supplied; bridge identifiers could not be compared.")
    elif bridge_ids and not overlap:
        warnings.append("No exact candidate field overlap found; inspect source schema before drawing conclusions.")

    return {
        "profile_type": "optc_tar_streaming_metadata_and_errata_profile_only",
        "source_archive": {
            "filename": path.name,
            "bytes": inventory["source_archive"]["bytes"],
            "sha256": inventory["source_archive"]["sha256"],
            "format": "uncompressed_tar",
        },
        "ground_truth_admitted": False,
        "attack_or_benign_labels_assigned": False,
        "semantic_joins_validated": False,
        "member_payloads_interpreted": True,
        "member_contents_parsed": True,
        "extraction_to_filesystem_performed": False,
        "execution_performed": False,
        "limits": {
            "max_archive_bytes": max_archive_bytes,
            "max_members": max_members,
            "max_member_bytes": max_member_bytes,
            "max_records_per_member": max_records_per_member,
            "max_uncompressed_bytes_per_member": max_uncompressed_bytes_per_member,
            "max_total_uncompressed_bytes": max_total_uncompressed_bytes,
            "max_selected_members": MAX_SELECTED_MEMBERS,
            "max_record_line_bytes": MAX_LINE_BYTES,
            "supported_archive_format": "uncompressed TAR only",
            "supported_member_format": "UTF-8 JSONL/NDJSON; gzip supported by .gz suffix",
            "note": "Archive SHA-256 covers the complete TAR. profiled_prefix_sha256 covers decompressed bytes read and is complete only when content_complete=true.",
        },
        "total_uncompressed_bytes_read": total_uncompressed,
        "groups": {name: _render_group(state) for name, state in states.items()},
        "candidate_bro_id_overlap": overlap,
        "warnings": warnings,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stream selected OpTC JSONL members from an uncompressed TAR without filesystem extraction."
    )
    parser.add_argument("--archive", required=True)
    parser.add_argument("--ecar-member", action="append", required=True)
    parser.add_argument("--ecar-bro-member", action="append", default=[])
    parser.add_argument("--bro-member", action="append", default=[])
    parser.add_argument("--max-archive-bytes", type=int, default=DEFAULT_MAX_ARCHIVE_BYTES)
    parser.add_argument("--max-members", type=int, default=DEFAULT_MAX_MEMBERS)
    parser.add_argument("--max-member-bytes", type=int, default=DEFAULT_MAX_MEMBER_BYTES)
    parser.add_argument("--max-records-per-member", type=int, default=250_000)
    parser.add_argument("--max-uncompressed-bytes-per-member", type=int, default=DEFAULT_MAX_UNCOMPRESSED_BYTES)
    parser.add_argument("--max-total-uncompressed-bytes", type=int, default=DEFAULT_MAX_TOTAL_UNCOMPRESSED_BYTES)
    parser.add_argument("--output", default="-")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report = profile_archive_members(
            args.archive,
            ecar_members=args.ecar_member,
            ecar_bro_members=args.ecar_bro_member,
            bro_members=args.bro_member,
            max_archive_bytes=args.max_archive_bytes,
            max_members=args.max_members,
            max_member_bytes=args.max_member_bytes,
            max_records_per_member=args.max_records_per_member,
            max_uncompressed_bytes_per_member=args.max_uncompressed_bytes_per_member,
            max_total_uncompressed_bytes=args.max_total_uncompressed_bytes,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"OpTC TAR streaming profiler failed: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if args.output == "-":
        print(rendered, end="")
        return 0
    output = Path(args.output)
    source = Path(args.archive)
    if output.resolve() == source.resolve() or output.is_symlink():
        print("OpTC TAR streaming profiler failed: report path must not overwrite or alias source archive", file=sys.stderr)
        return 2
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    except OSError as exc:
        print(f"OpTC TAR streaming profiler failed while writing report: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
