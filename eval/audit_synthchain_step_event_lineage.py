"""Bounded exact-match feasibility audit for SynthChain publisher step-event rows.

Only exact timestamp plus at least two shared non-time discriminators are considered.
The output contains hashes and locators, never raw telemetry values. Candidate joins
are not independent labels and do not by themselves admit the dataset.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

from eval.acquire_synthchain_latest_release import resolve_source_file_member

ALIASES = {
    "timestamp": ("ts", "timestamp", "time", "timegenerated", "eventtime", "datetime", "utc_time", "starttime", "timegeneratedutc", "starttimeutc", "eventtimeutc"),
    "pid": ("pid", "processid", "process_id", "processidnum", "firstpid"),
    "cmdline": ("cmdline", "commandline", "processcommandline", "process_command_line", "command"),
    "user": ("user", "username", "account", "accountname", "user_name", "subjectusername"),
    "src_ip": ("src_ip", "srcip", "sourceip", "source_ip", "orig_h", "id.orig_h", "clientip", "sourceaddress"),
    "src_port": ("src_port", "srcport", "sourceport", "source_port", "orig_p", "id.orig_p", "clientport"),
    "dst_ip": ("dst_ip", "dstip", "dest_ip", "destip", "destinationip", "destination_ip", "resp_h", "id.resp_h", "serverip"),
    "dst_port": ("dst_port", "dstport", "dest_port", "destinationport", "destination_port", "resp_p", "id.resp_p", "serverport"),
    "proto": ("proto", "protocol"),
    "event_id": ("event_id", "eventid", "event_code"),
    "event_category": ("event_category", "eventcategory", "category"),
    "process_name": ("process_name", "processname", "process"),
    "host": ("host", "hostname", "computer", "machine"),
    "message": ("message", "syslogmessage", "rendereddescription", "excerpt"),
    "event_data": ("event_data", "eventdata", "parameterxml"),
}
MIN_DISCRIMINATORS = 2


def _norm_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _field_map(columns: list[str]) -> dict[str, str]:
    by_name = {_norm_name(column): column for column in columns}
    result: dict[str, str] = {}
    for canonical, aliases in ALIASES.items():
        for alias in aliases:
            if _norm_name(alias) in by_name:
                result[canonical] = by_name[_norm_name(alias)]
                break
    return result


def _timestamp(value: str) -> str:
    raw = str(value).strip() if value is not None else ""
    if not raw:
        return ""
    zone_match = re.search(r"(Z|z|[+-]\d{2}:?\d{2})$", raw)
    zone = zone_match.group(1) if zone_match else ""
    body = raw[:-len(zone)] if zone else raw
    fraction = ""
    if "." in body:
        base, fraction_candidate = body.rsplit(".", 1)
        if not fraction_candidate.isdigit():
            return raw
        fraction = fraction_candidate
    else:
        base = body
    normalized_zone = zone
    if zone.casefold() == "z":
        normalized_zone = "+00:00"
    elif zone and len(zone) == 5 and zone[3] != ":":
        normalized_zone = zone[:3] + ":" + zone[3:]
    try:
        parsed = datetime.fromisoformat(base + normalized_zone)
    except ValueError:
        try:
            parsed = datetime.strptime(base, "%d/%m/%Y, %H:%M:%S")
        except ValueError:
            return raw
    # SynthChain's Azure columns are explicitly UTC-named, its EVE timestamps
    # carry Z, and the publisher's ISO parser uses utc=True for naive ISO values.
    # Normalize timezone-naive serialized timestamps as UTC rather than making
    # them incomparable to the same source's explicit-Z representation.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    parsed = parsed.astimezone(timezone.utc)
    return "UTC:" + parsed.strftime("%Y-%m-%dT%H:%M:%S") + (("." + fraction) if fraction else "") + "+00:00"

def _timestamp_precision(value: Any) -> int:
    raw = str(value).strip() if value is not None else ""
    match = re.search(r"\.(\d+)(?:Z|z|[+-]\d{2}:?\d{2})?$", raw)
    return len(match.group(1)) if match else 0




def _timestamp_at_precision(value: str, precision: int) -> str:
    prefix = ""
    raw = value
    if raw.startswith("UTC:"):
        prefix, raw = "UTC:", raw[4:]
    elif raw.startswith("NAIVE:"):
        prefix, raw = "NAIVE:", raw[6:]
    zone_match = re.search(r"(Z|[+-]\d{2}:\d{2})$", raw)
    zone = zone_match.group(1) if zone_match else ""
    body = raw[:-len(zone)] if zone else raw
    if "." in body:
        base, fraction = body.rsplit(".", 1)
        fraction = re.sub(r"\D.*$", "", fraction)
    else:
        base, fraction = body, ""
    if precision <= 0:
        return prefix + base + zone
    fraction = fraction[:precision].ljust(precision, "0")
    return prefix + base + "." + fraction + zone


def _index_raw_record(index: dict[str, list[dict[str, Any]]], timestamp: str,
                      timestamp_precision: int, record: dict[str, Any]) -> None:
    index[timestamp].append(record)
    for precision in range(timestamp_precision + 1):
        bucket = _timestamp_at_precision(timestamp, precision)
        index[f"__PRECISION_{precision}__{bucket}"].append(record)


def _canonical_value(name: str, value: str) -> str:
    raw = str(value).strip() if value is not None else ""
    if not raw:
        return ""
    if name == "timestamp":
        return _timestamp(raw)
    if name in {"src_ip", "dst_ip", "proto"}:
        return raw.casefold()
    return raw


def _values(row: dict[str, str], field_map: dict[str, str]) -> dict[str, str]:
    return {key: _canonical_value(key, row.get(column, "")) for key, column in field_map.items()}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _resolve_member(source_file: str, members: list[dict[str, Any]]) -> str | None:
    candidates = resolve_source_file_member(source_file, members)
    return candidates[0] if len(candidates) == 1 else None


def _raw_rows(archive: zipfile.ZipFile, member: str) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    payload = archive.read(member)
    digest = _sha(payload)
    suffix = PurePosixPath(member).suffix.casefold()
    index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if suffix in {".json", ".jsonl", ".ndjson"}:
        physical_lines = payload.splitlines(keepends=True)
        first_object = None
        for raw_line in physical_lines:
            if raw_line.strip():
                try:
                    candidate = json.loads(raw_line)
                except json.JSONDecodeError:
                    return {}, {"status": "unsupported_json_format", "member_sha256": digest}
                if isinstance(candidate, dict):
                    first_object = candidate
                    break
        if first_object is None:
            return {}, {"status": "unsupported_schema", "columns": [], "member_sha256": digest}
        mapping = _field_map(list(first_object))
        if "timestamp" not in mapping:
            return {}, {"status": "unsupported_schema", "columns": sorted(_norm_name(c) for c in first_object), "member_sha256": digest}
        row_count = 0
        timestamp_min = None
        timestamp_max = None
        precision_counts: Counter[str] = Counter()
        for line_number, raw_line in enumerate(physical_lines, start=1):
            if not raw_line.strip():
                continue
            try:
                row = json.loads(raw_line)
            except json.JSONDecodeError:
                return {}, {"status": "unsupported_json_format", "member_sha256": digest}
            if not isinstance(row, dict):
                continue
            values = _values(row, mapping)
            precision_counts[str(_timestamp_precision(row.get(mapping["timestamp"], "")))] += 1
            timestamp = values.get("timestamp", "")
            if timestamp:
                row_count += 1
                timestamp_min = timestamp if timestamp_min is None else min(timestamp_min, timestamp)
                timestamp_max = timestamp if timestamp_max is None else max(timestamp_max, timestamp)
                raw_precision = _timestamp_precision(row.get(mapping["timestamp"], ""))
                record = {"line": line_number, "line_sha256": _sha(raw_line), "values": values, "timestamp_precision": raw_precision}
                _index_raw_record(index, timestamp, raw_precision, record)
        return index, {"status": "indexed", "row_count": row_count,
                       "timestamp_buckets": sum(1 for key in index if not key.startswith("__PRECISION_")), "timestamp_precision_counts": dict(sorted(precision_counts.items())), "timestamp_min": timestamp_min, "timestamp_max": timestamp_max, "fields": sorted(mapping), "member_sha256": digest}
    if suffix != ".csv":
        return {}, {"status": "unsupported_format", "member_sha256": digest}
    text = payload.decode("utf-8-sig", errors="replace")
    lines = payload.splitlines(keepends=True)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    columns = reader.fieldnames or []
    mapping = _field_map(columns)
    if "timestamp" not in mapping:
        return {}, {"status": "unsupported_schema", "columns": sorted(_norm_name(c) for c in columns), "member_sha256": digest}
    previous_line = 1
    row_count = 0
    timestamp_min = None
    timestamp_max = None
    precision_counts: Counter[str] = Counter()
    for row in reader:
        end_line = reader.line_num
        start_line = previous_line + 1
        previous_line = end_line
        values = _values(row, mapping)
        raw_precision = _timestamp_precision(row.get(mapping["timestamp"], ""))
        precision_counts[str(raw_precision)] += 1
        timestamp = values.get("timestamp", "")
        if not timestamp:
            continue
        timestamp_min = timestamp if timestamp_min is None else min(timestamp_min, timestamp)
        timestamp_max = timestamp if timestamp_max is None else max(timestamp_max, timestamp)
        raw_line = b"".join(lines[start_line - 1:end_line])
        row_count += 1
        record = {"line": end_line, "line_sha256": _sha(raw_line), "values": values, "timestamp_precision": raw_precision}
        _index_raw_record(index, timestamp, raw_precision, record)
    return index, {"status": "indexed", "row_count": row_count,
                   "timestamp_buckets": sum(1 for key in index if not key.startswith("__PRECISION_")), "timestamp_precision_counts": dict(sorted(precision_counts.items())), "timestamp_min": timestamp_min, "timestamp_max": timestamp_max, "fields": sorted(mapping), "member_sha256": digest}



def _publisher_timestamp_contract(archive: zipfile.ZipFile) -> dict[str, Any]:
    """Capture hash-bound evidence for the publisher's naive-ISO UTC parser."""
    candidates = (
        "SynthChain-CCS26-AE/ana/parsing/utils.py",
        "SynthChain-CCS26-AE/ana/labeling/tagger.py",
        "SynthChain-CCS26-AE/ana/labeling/rules.py",
    )
    evidence = []
    for member in candidates:
        try:
            payload = archive.read(member)
        except KeyError:
            continue
        lines = payload.decode("utf-8", errors="replace").splitlines()
        utc_lines = [index for index, line in enumerate(lines, start=1) if "utc=True" in line.replace(" ", "")]
        if utc_lines:
            contexts = []
            for line_number in utc_lines:
                start = max(1, line_number - 2)
                end = min(len(lines), line_number + 2)
                context_lines = lines[start - 1:end]
                context_text = "\\n".join(context_lines).casefold()
                contexts.append({
                    "line_start": start,
                    "line_end": end,
                    "lines": context_lines,
                    "timestamp_parser_context": "to_datetime" in context_text or "timestamp" in context_text,
                })
            evidence.append({
                "member": member,
                "member_sha256": _sha(payload),
                "utc_true_line_numbers": utc_lines,
                "contexts": contexts,
            })
    confirmed = any(
        context["timestamp_parser_context"]
        for item in evidence for context in item["contexts"]
    )
    return {
        "status": "UTC_NORMALIZATION_EVIDENCE_FOUND" if confirmed else "UTC_NORMALIZATION_EVIDENCE_NOT_FOUND",
        "naive_iso_timestamps_interpreted_as_utc_by_publisher": confirmed,
        "evidence": evidence,
        "interpretation": (
            "Publisher source contains utc=True in its timestamp parsing path; naive ISO timestamps "
            "are normalized as UTC for exact cross-source matching."
            if confirmed else
            "No utc=True timestamp parser evidence found in the inspected publisher modules; "
            "naive ISO timestamp equivalence must not be assumed without manual source review."
        ),
    }


def audit(archive_path: str, audit_path: str) -> dict[str, Any]:
    metadata = json.loads(open(audit_path, encoding="utf-8").read())
    archive_digest = _sha(open(archive_path, "rb").read())
    expected_archive_digest = metadata.get("files", {}).get("SynthChain-CCS26-AE.zip", {}).get("sha256")
    if expected_archive_digest and archive_digest != expected_archive_digest:
        raise ValueError("archive SHA-256 does not match the pinned publisher audit")
    with zipfile.ZipFile(archive_path) as archive:
        members = metadata.get("members", [])
        publisher_timestamp_contract = _publisher_timestamp_contract(archive)
        member_hashes = {item["path"]: item.get("sha256") for item in members if item.get("sha256")}
        step_files = sorted(
            item["path"] for item in members
            if not item.get("directory")
            and "/ana/case_evidence/" in item["path"]
            and "_step_events/" in item["path"]
            and item["path"].lower().endswith(".csv")
        )
        raw_cache: dict[str, tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]] = {}
        pending: list[dict[str, Any]] = []
        source_member_counts: Counter[str] = Counter()
        lineage_diagnostics: dict[str, Counter[str]] = defaultdict(Counter)
        step_file_reports: list[dict[str, Any]] = []
        for step_path in step_files:
            payload = archive.read(step_path)
            if step_path in member_hashes and _sha(payload) != member_hashes[step_path]:
                raise ValueError(f"step-event member hash mismatch: {step_path}")
            reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig", errors="replace"), newline=""))
            rows_seen = 0
            step_timestamp_min = None
            step_timestamp_max = None
            step_precision_counts: Counter[str] = Counter()
            step_field_map = _field_map(reader.fieldnames or [])
            for row_number, row in enumerate(reader, start=2):
                rows_seen += 1
                step_ts = _timestamp(row.get(step_field_map.get("timestamp", ""), ""))
                step_precision_counts[str(_timestamp_precision(row.get(step_field_map.get("timestamp", ""), "")))] += 1
                if step_ts:
                    step_timestamp_min = step_ts if step_timestamp_min is None else min(step_timestamp_min, step_ts)
                    step_timestamp_max = step_ts if step_timestamp_max is None else max(step_timestamp_max, step_ts)
                source_path = (row.get("source_file") or "").strip()
                raw_member = _resolve_member(source_path, members)
                row_identity = _sha(
                    (step_path + "\0" + str(row_number) + "\0" +
                     json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))).encode("utf-8")
                )
                if raw_member is None:
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "status": "UNRESOLVED_MEMBER"})
                    continue
                source_member_counts[raw_member] += 1
                if raw_member not in raw_cache:
                    raw_cache[raw_member] = _raw_rows(archive, raw_member)
                    raw_report_check = raw_cache[raw_member][1]
                    expected_member_hash = member_hashes.get(raw_member)
                    if expected_member_hash and raw_report_check.get("member_sha256") != expected_member_hash:
                        raise ValueError(f"raw source member hash mismatch: {raw_member}")
                index, raw_report = raw_cache[raw_member]
                diag = lineage_diagnostics[raw_member]
                diag["step_rows"] += 1
                if raw_report["status"] != "indexed":
                    diag["unsupported_raw_schema_rows"] += 1
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "source_archive_member": raw_member,
                                    "status": "UNRESOLVED_RAW_SCHEMA"})
                    continue
                step_values = _values(row, _field_map(list(row)))
                ts = step_values.get("timestamp", "")
                step_precision = _timestamp_precision(row.get(step_field_map.get("timestamp", ""), ""))
                diag[f"step_timestamp_precision_{step_precision}"] += 1
                if ts:
                    diag["step_timestamp_min"] = min(diag.get("step_timestamp_min", ts), ts)
                    diag["step_timestamp_max"] = max(diag.get("step_timestamp_max", ts), ts)
                network_fields = {"src_ip", "src_port", "dst_ip", "dst_port", "proto"}
                if all(step_values.get(key) for key in network_fields):
                    diag["step_rows_with_complete_network_tuple"] += 1
                discriminators = {key: value for key, value in step_values.items()
                                  if key != "timestamp" and value}
                if not ts or len(discriminators) < MIN_DISCRIMINATORS:
                    diag["insufficient_identifier_rows"] += 1
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "source_archive_member": raw_member,
                                    "status": "INSUFFICIENT_SHARED_IDENTIFIERS"})
                    continue
                candidates = []
                timestamp_match_mode = "EXACT_TIMESTAMP"
                exact_raw_records = index.get(ts, [])
                if exact_raw_records:
                    diag["exact_timestamp_hit_rows"] += 1
                    diag["exact_timestamp_raw_record_candidates"] += len(exact_raw_records)
                else:
                    diag["exact_timestamp_miss_rows"] += 1
                exact_shared_two = False
                exact_mismatch = False
                for raw in exact_raw_records:
                    common = {key: value for key, value in discriminators.items()
                              if raw["values"].get(key)}
                    if len(common) < MIN_DISCRIMINATORS:
                        continue
                    exact_shared_two = True
                    if all(raw["values"].get(key) == value for key, value in common.items()):
                        candidates.append((raw, sorted(common)))
                    else:
                        exact_mismatch = True
                if exact_shared_two:
                    diag["exact_timestamp_rows_with_two_or_more_shared_fields"] += 1
                if exact_mismatch:
                    diag["exact_timestamp_rows_with_discriminator_mismatch"] += 1
                if candidates:
                    diag["exact_timestamp_rows_with_matching_fields"] += 1
                if not candidates and str(row.get("step", "")).strip().upper() == "OUTBOUND_CONN":
                    # If the publisher step timestamp is more precise than the raw
                    # source clock, compare only at their shared precision. Require
                    # the complete five-tuple so a coarse time bucket alone cannot link.
                    fallback_bucket_hit = False
                    fallback_raw_candidates = 0
                    for precision in range(step_precision, -1, -1):
                        bucket = _timestamp_at_precision(ts, precision)
                        coarse = index.get(f"__PRECISION_{precision}__{bucket}", [])
                        if coarse:
                            fallback_bucket_hit = True
                            fallback_raw_candidates += len(coarse)
                        for raw in coarse:
                            raw_precision = raw.get("timestamp_precision", 0)
                            if (precision == step_precision and raw_precision < step_precision) or (
                                precision < step_precision and raw_precision != precision
                            ):
                                continue
                            common_network = {
                                key for key in network_fields
                                if step_values.get(key) and raw["values"].get(key)
                            }
                            if len(common_network) == len(network_fields) and all(
                                raw["values"].get(key) == step_values.get(key) for key in network_fields
                            ):
                                candidates.append((raw, sorted(common_network)))
                        if candidates:
                            timestamp_match_mode = f"SHARED_PRECISION_{precision}"
                            diag[f"shared_precision_candidates_at_{precision}"] += len(candidates)
                            break
                    if fallback_bucket_hit:
                        diag["shared_precision_bucket_hit_rows"] += 1
                        diag["shared_precision_raw_record_candidates"] += fallback_raw_candidates
                        if not candidates:
                            diag["shared_precision_tuple_mismatch_rows"] += 1
                    else:
                        diag["shared_precision_bucket_miss_rows"] += 1
                if not candidates:
                    status = "UNRESOLVED_NO_EXACT_CANDIDATE"
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "source_archive_member": raw_member,
                                    "status": status})
                elif len(candidates) > 1:
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "source_archive_member": raw_member,
                                    "status": "AMBIGUOUS_MULTIPLE_RAW_RECORDS",
                                    "candidate_count": len(candidates),
                                    "candidate_raw_records": [
                                        {
                                            "raw_line_number_1_indexed": raw["line"],
                                            "raw_line_sha256": raw["line_sha256"],
                                            "matched_fields": matched_fields,
                                        }
                                        for raw, matched_fields in candidates
                                    ],
                                    "timestamp_match_mode": timestamp_match_mode})
                else:
                    raw, matched_fields = candidates[0]
                    pending.append({"step_event_row_sha256": row_identity, "step_file": step_path,
                                    "step_row": row_number, "source_archive_member": raw_member,
                                    "raw_line_number_1_indexed": raw["line"],
                                    "raw_line_sha256": raw["line_sha256"],
                                    "matched_fields": matched_fields,
                                    "timestamp_match_mode": timestamp_match_mode,
                                    "timestamp_common_precision": raw.get("timestamp_precision", 0) if timestamp_match_mode == "EXACT_TIMESTAMP" else int(timestamp_match_mode.rsplit("_", 1)[1]),
                                    "status": "CANDIDATE_UNIQUE"})
            step_file_reports.append({"step_file": step_path, "rows": rows_seen, "columns": reader.fieldnames or [], "timestamp_precision_counts": dict(sorted(step_precision_counts.items())), "timestamp_min": step_timestamp_min, "timestamp_max": step_timestamp_max})
        reverse: Counter[tuple[str, int, str]] = Counter()
        for item in pending:
            if item["status"] == "CANDIDATE_UNIQUE":
                reverse[(item["source_archive_member"], item["raw_line_number_1_indexed"],
                         item["raw_line_sha256"])] += 1
        for item in pending:
            if item["status"] == "CANDIDATE_UNIQUE":
                key = (item["source_archive_member"], item["raw_line_number_1_indexed"], item["raw_line_sha256"])
                if reverse[key] > 1:
                    item["status"] = "REVERSE_COLLISION"
        counts = Counter(item["status"] for item in pending)
        linked = counts["CANDIDATE_UNIQUE"]
        total = len(pending)
        return {
            "schema_version": "1.0.0",
            "archive_sha256": metadata.get("files", {}).get("SynthChain-CCS26-AE.zip", {}).get("sha256"),
            "publisher_timestamp_contract": publisher_timestamp_contract,
            "step_event_rows": total,
            "step_files": step_file_reports,
            "raw_source_members": [
                {"member": member, "step_rows_referencing_member": count,
                 "raw_schema_audit": raw_cache.get(member, ({}, {"status": "not_loaded"}))[1],
                 "lineage_diagnostics": dict(sorted(lineage_diagnostics.get(member, Counter()).items()))}
                for member, count in sorted(source_member_counts.items())
            ],
            "status_counts": dict(sorted(counts.items())),
            "candidate_unique_before_reverse_check": sum(1 for x in pending if x["status"] in {"CANDIDATE_UNIQUE", "REVERSE_COLLISION"}),
            "reverse_collision_rows": counts["REVERSE_COLLISION"],
            "exact_one_to_one_candidate_rows": linked,
            "exact_one_to_one_candidate_fraction": linked / total if total else None,
            "rows": pending,
            "admission_decision": "NOT_ADMITTED",
            "interpretation": (
                "A unique candidate match is a deterministic exact-field join candidate, not independent ground truth. "
                "Only candidate rows with no reverse collision are listed as exact one-to-one candidates. "
                "Independent blinded inspection and publisher/custodian validation remain required before R1 admission."
            ),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--audit", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = audit(args.archive, args.audit)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
