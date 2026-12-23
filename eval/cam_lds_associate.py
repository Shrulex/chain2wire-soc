"""Build conservative, non-causal time-window candidates across CAM-LDS logs.

This is an association/coverage experiment only. It does not infer causal
provenance, successful attack outcomes, benign labels, or MITRE technique labels.
Only bounded metadata is emitted; raw log lines and endpoint/user values are not.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from eval.cam_lds_labels import normalize_attackmate_archive

MAX_HOST_FILES = 128
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_MEMBER_BYTES = 256 * 1024 * 1024
MAX_LINE_BYTES = 1024 * 1024
MAX_HOST_EVENTS = 300_000
MAX_CANDIDATES_PER_COMMAND = 10

ISO_TIMESTAMP = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
    r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
)
AUDIT_TIMESTAMP = re.compile(r"\baudit\((?P<epoch>\d+(?:\.\d+)?):\d+\)")
AUDIT_TYPE = re.compile(r"\btype=(?P<kind>[A-Z_]+)\b")
AUTH_FAILURE = re.compile(r"\b(Failed password|authentication failure|Invalid user)\b", re.I)
AUTH_SUCCESS = re.compile(r"\bAccepted (password|publickey)\b", re.I)
SUDO_EVENT = re.compile(r"\bsudo\b", re.I)


def _parse_timestamp(value: Any) -> datetime | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < 1_000_000_000 or value > 4_102_444_800:
            return None
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    try:
        numeric = float(raw)
        return _parse_timestamp(numeric)
    except ValueError:
        pass
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed


def _line_timestamp(text: str) -> datetime | None:
    audit = AUDIT_TIMESTAMP.search(text)
    if audit:
        return _parse_timestamp(float(audit.group("epoch")))
    match = ISO_TIMESTAMP.search(text)
    if match:
        return _parse_timestamp(match.group("ts"))
    # Yearless syslog timestamps are intentionally not guessed.
    return None


def _source_kind(member: str) -> str | None:
    name = member.lower()
    if "/attackmate.json" in name:
        return None
    if "/suricata/" in name and name.endswith(".json"):
        return "suricata"
    if "/wazuh/" in name and ("alerts" in name or "ossec-alerts" in name):
        return "wazuh"
    if name.endswith("/audit.log") or "/audit/" in name:
        return "auditd"
    if name.endswith("/auth.log"):
        return "auth"
    if name.endswith("/kern.log"):
        return "kernel"
    if name.endswith("/syslog"):
        return "syslog"
    return None


def _host_path_group(member: str) -> str:
    parts = Path(member).parts
    return parts[1] if len(parts) > 2 else "unknown"


def _host_path_role(group: str) -> str:
    if group == "attacker":
        return "attacker_host"
    if group == "wazuh":
        return "siem_manager"
    return "environment_host"


def _event_category(source: str, record: dict[str, Any] | None, text: str) -> tuple[str, str | None]:
    if record is not None:
        if source == "suricata":
            return str(record.get("event_type") or "network_event")[:80], (
                str(record.get("app_proto"))[:80] if record.get("app_proto") is not None else None
            )
        if source == "wazuh":
            rule = record.get("rule") if isinstance(record.get("rule"), dict) else {}
            decoder = record.get("decoder") if isinstance(record.get("decoder"), dict) else {}
            rule_id = rule.get("id")
            decoder_name = decoder.get("name")
            return "wazuh_alert", str(rule_id or decoder_name or "unspecified")[:80]
        return "json_event", None
    if source == "auditd":
        match = AUDIT_TYPE.search(text)
        return "audit_record", match.group("kind") if match else None
    if source == "auth":
        if AUTH_FAILURE.search(text):
            return "authentication_failure", None
        if AUTH_SUCCESS.search(text):
            return "authentication_success", None
        if SUDO_EVENT.search(text):
            return "sudo_activity", None
        return "authentication_log_record", None
    return f"{source}_log_record", None


def _hash_event_id(archive_sha: str, member: str, line_no: int, raw: bytes) -> str:
    line_sha = hashlib.sha256(raw).hexdigest()
    identity = f"{archive_sha}:{member}:{line_no}:{line_sha}".encode()
    return hashlib.sha256(identity).hexdigest()


def _host_member_candidates(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    candidates = []
    for info in archive.infolist():
        if info.is_dir() or info.file_size <= 0 or info.file_size > MAX_MEMBER_BYTES:
            continue
        source = _source_kind(info.filename)
        if source is None:
            continue
        suffix = Path(info.filename).suffix.lower()
        if source in {"suricata", "wazuh"} and suffix not in {".json", ".jsonl"}:
            continue
        if source not in {"suricata", "wazuh"} and suffix not in {".log", ".txt"}:
            continue
        candidates.append(info)
    priority = {"suricata": 0, "wazuh": 1, "auditd": 2, "auth": 3, "kernel": 4, "syslog": 5}
    candidates.sort(key=lambda info: (
        priority.get(_source_kind(info.filename) or "", 9),
        info.filename.lower(),
    ))
    return candidates[:MAX_HOST_FILES]


def _read_host_events(
    archive: zipfile.ZipFile,
    *,
    archive_sha: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    infos = _host_member_candidates(archive)
    total_member_bytes = 0
    events: list[dict[str, Any]] = []
    source_counts: Counter[str] = Counter()
    role_counts: Counter[str] = Counter()
    no_timestamp = Counter()
    parse_errors = Counter()
    timezone_counts = Counter()
    offset_counts_by_group: dict[str, Counter[str]] = {}
    members_used = []
    for info in infos:
        if total_member_bytes + info.file_size > MAX_TOTAL_MEMBER_BYTES:
            continue
        total_member_bytes += info.file_size
        member = info.filename
        source = _source_kind(member) or "unknown"
        members_used.append(member)
        with archive.open(info) as stream:
            for line_no, raw in enumerate(stream, start=1):
                if len(raw) > MAX_LINE_BYTES:
                    parse_errors[source] += 1
                    continue
                stripped = raw.strip()
                if not stripped:
                    continue
                record = None
                text = stripped.decode("utf-8", errors="replace")
                if source in {"suricata", "wazuh"}:
                    try:
                        parsed = json.loads(text)
                        if not isinstance(parsed, dict):
                            parse_errors[source] += 1
                            continue
                        record = parsed
                    except json.JSONDecodeError:
                        parse_errors[source] += 1
                        continue
                    timestamp_value = None
                    for key in ("timestamp", "@timestamp", "time", "ts", "event_time"):
                        if key in record:
                            timestamp_value = record[key]
                            break
                    event_time = _parse_timestamp(timestamp_value)
                else:
                    event_time = _line_timestamp(text)
                if event_time is None:
                    no_timestamp[source] += 1
                    continue
                aware = event_time.tzinfo is not None
                timezone_counts["aware" if aware else "unspecified"] += 1
                category, subcategory = _event_category(source, record, text)
                path_group = _host_path_group(member)
                path_role = _host_path_role(path_group)
                if aware:
                    offset = event_time.utcoffset()
                    if offset is not None:
                        offset_label = f"{int(offset.total_seconds()):+d}"
                        offset_counts_by_group.setdefault(path_group, Counter())[offset_label] += 1
                event = {
                    "event_id": _hash_event_id(archive_sha, member, line_no, raw),
                    "member": member,
                    "host_path_group": path_group,
                    "host_path_role": path_role,
                    "source": source,
                    "event_category": category,
                    "event_subcategory": subcategory,
                    "timestamp_iso": event_time.isoformat(),
                    "timestamp_timezone": "aware" if aware else "unspecified",
                    "_datetime": event_time,
                }
                events.append(event)
                source_counts[source] += 1
                role_counts[path_role] += 1
                if len(events) >= MAX_HOST_EVENTS:
                    break
            if len(events) >= MAX_HOST_EVENTS:
                break
    summary = {
        "candidate_host_log_member_count": len(infos),
        "host_log_members_used": members_used,
        "host_event_count": len(events),
        "host_events_by_source": dict(sorted(source_counts.items())),
        "host_events_by_path_role": dict(sorted(role_counts.items())),
        "host_events_without_parseable_timestamp_by_source": dict(sorted(no_timestamp.items())),
        "host_event_parse_errors_by_source": dict(sorted(parse_errors.items())),
        "host_event_timestamp_timezone_counts": dict(sorted(timezone_counts.items())),
        "host_event_utc_offset_counts_by_path_group": {
            group: dict(sorted(counts.items()))
            for group, counts in sorted(offset_counts_by_group.items())
        },
        "member_bytes_considered": total_member_bytes,
        "event_limit_reached": len(events) >= MAX_HOST_EVENTS,
    }
    return events, summary


def associate_archive(
    archive_path: str | Path,
    *,
    expected_md5: str,
    window_seconds: float = 5.0,
) -> dict[str, Any]:
    if window_seconds <= 0 or window_seconds > 300:
        raise ValueError("window_seconds must be > 0 and <= 300")
    path = Path(archive_path)
    if not path.is_file() or not zipfile.is_zipfile(path):
        raise ValueError("archive must be an existing ZIP file")
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            md5.update(chunk)
    if md5.hexdigest().lower() != expected_md5.lower():
        raise ValueError("archive MD5 does not match the pinned source")
    archive_sha = sha256.hexdigest()

    attackmate = normalize_attackmate_archive(path, expected_md5=expected_md5)
    attack_events = []
    for event in attackmate["events"]:
        parsed_time = _parse_timestamp(event.get("timestamp_raw"))
        attack_events.append({
            "event_id": event["event_id"],
            "record_index": event["record_index"],
            "action_type": event["action_type"],
            "timestamp_raw": event.get("timestamp_raw"),
            "timestamp_timezone": (
                "aware" if parsed_time is not None and parsed_time.tzinfo is not None
                else "unspecified" if parsed_time is not None
                else "unparseable"
            ),
            "_datetime": parsed_time,
        })

    with zipfile.ZipFile(path) as archive:
        host_events, host_summary = _read_host_events(archive, archive_sha=archive_sha)

    naive_events = sorted(
        (event for event in host_events if event["_datetime"].tzinfo is None),
        key=lambda event: event["_datetime"],
    )
    attacker_naive_events = sorted(
        (event for event in naive_events if event["host_path_role"] == "attacker_host"),
        key=lambda event: event["_datetime"],
    )
    attacker_aware_events = sorted(
        (
            event for event in host_events
            if event["host_path_role"] == "attacker_host"
            and event["_datetime"].tzinfo is not None
        ),
        key=lambda event: event["_datetime"].astimezone(timezone.utc),
    )
    attacker_naive_times = [event["_datetime"] for event in attacker_naive_events]
    attacker_aware_times = [
        event["_datetime"].astimezone(timezone.utc) for event in attacker_aware_events
    ]
    attacker_offset_counts = Counter(
        int(event["_datetime"].utcoffset().total_seconds())
        for event in attacker_aware_events
        if event["_datetime"].utcoffset() is not None
    )
    timezone_calibration = {
        "status": "unavailable",
        "verified": False,
        "assumption": "AttackMate process uses the same timezone offset as the attacker-host log writer; this is not independently verified.",
        "offset_seconds": None,
        "sample_count": sum(attacker_offset_counts.values()),
        "offset_counts": {str(key): value for key, value in sorted(attacker_offset_counts.items())},
        "source": "attacker_host_path_group_log_timestamps",
    }
    if len(attacker_offset_counts) == 1 and sum(attacker_offset_counts.values()) >= 5:
        calibrated_offset_seconds = next(iter(attacker_offset_counts))
        timezone_calibration.update({
            "status": "consistent_attacker_host_offset_hypothesis",
            "offset_seconds": calibrated_offset_seconds,
        })
    elif len(attacker_offset_counts) > 1:
        timezone_calibration["status"] = "multiple_offsets_no_automatic_calibration"
    elif sum(attacker_offset_counts.values()) < 5:
        timezone_calibration["status"] = "insufficient_attacker_host_offset_samples"

    associations = []
    summary_counts = Counter()
    total_candidate_links = 0
    sensitivity_windows = (1, 5, 30, 60)
    sensitivity_counts = {str(window): Counter() for window in sensitivity_windows}
    for attack in attack_events:
        attack_time = attack["_datetime"]
        candidates = []
        basis = None
        pool = []
        search_times = None
        search_attack_time = None
        if attack_time is None:
            status = "unmatched_unparseable_attackmate_timestamp"
            incompatible_count = len(host_events)
        elif attack_time.tzinfo is None and timezone_calibration["status"] == "consistent_attacker_host_offset_hypothesis":
            offset = timezone(timedelta(seconds=timezone_calibration["offset_seconds"]))
            calibrated_time = attack_time.replace(tzinfo=offset).astimezone(timezone.utc)
            index = bisect_left(attacker_aware_times, calibrated_time - timedelta(seconds=window_seconds))
            end = bisect_right(attacker_aware_times, calibrated_time + timedelta(seconds=window_seconds))
            pool = attacker_aware_events[index:end]
            attack_time = attack_time.replace(tzinfo=offset)
            search_times = attacker_aware_times
            search_attack_time = calibrated_time
            basis = "same_attacker_host_fixed_offset_hypothesis_utc"
            incompatible_count = len(host_events) - len(attacker_aware_events)
        elif attack_time.tzinfo is None:
            index = bisect_left(attacker_naive_times, attack_time - timedelta(seconds=window_seconds))
            end = bisect_right(attacker_naive_times, attack_time + timedelta(seconds=window_seconds))
            pool = attacker_naive_events[index:end]
            search_times = attacker_naive_times
            search_attack_time = attack_time
            basis = "same_attacker_host_timezone_unspecified_wall_clock"
            incompatible_count = len(host_events) - len(attacker_naive_events)
        else:
            target = attack_time.astimezone(timezone.utc)
            index = bisect_left(attacker_aware_times, target - timedelta(seconds=window_seconds))
            end = bisect_right(attacker_aware_times, target + timedelta(seconds=window_seconds))
            pool = attacker_aware_events[index:end]
            search_times = attacker_aware_times
            search_attack_time = target
            basis = "same_attacker_host_timezone_aware_utc"
            incompatible_count = len(host_events) - len(attacker_aware_events)

        for window in sensitivity_windows:
            metrics = sensitivity_counts[str(window)]
            if search_times is None or search_attack_time is None:
                metrics["unparseable_command_timestamps"] += 1
                continue
            lower = search_attack_time - timedelta(seconds=window)
            upper = search_attack_time + timedelta(seconds=window)
            left = bisect_left(search_times, lower)
            right = bisect_right(search_times, upper)
            count = right - left
            metrics["commands_with_candidates"] += int(count > 0)
            metrics["commands_with_one_candidate"] += int(count == 1)
            metrics["commands_with_multiple_candidates"] += int(count > 1)
            metrics["unmatched_commands"] += int(count == 0)
            metrics["candidate_links"] += count

        for host in pool:
            host_time = host["_datetime"]
            if basis is not None and basis.endswith("_utc"):
                delta = (host_time.astimezone(timezone.utc) - attack_time.astimezone(timezone.utc)).total_seconds()
            else:
                delta = (host_time - attack_time).total_seconds()
            candidates.append((abs(delta), delta, host))
        candidates.sort(key=lambda item: (item[0], item[2]["event_id"]))
        total = len(candidates)
        if attack_time is not None:
            if total == 0:
                status = "unmatched"
            elif total == 1:
                status = "one_temporal_candidate"
            else:
                status = "ambiguous_multiple_temporal_candidates"
        total_candidate_links += len(candidates)
        summary_counts[status] += 1
        if basis == "same_attacker_host_fixed_offset_hypothesis_utc":
            summary_counts["attackmate_timezone_offset_hypothesis_applied"] += 1
        elif basis == "same_attacker_host_timezone_unspecified_wall_clock":
            summary_counts["attackmate_timezone_unspecified_same_attacker_host_compared"] += 1
        elif basis == "same_attacker_host_timezone_aware_utc":
            summary_counts["attackmate_timezone_aware_same_attacker_host_compared"] += 1
        links = []
        for _, delta, host in candidates[:MAX_CANDIDATES_PER_COMMAND]:
            links.append({
                "host_event_id": host["event_id"],
                "host_path_group": host["host_path_group"],
                "host_path_role": host["host_path_role"],
                "source": host["source"],
                "event_category": host["event_category"],
                "event_subcategory": host["event_subcategory"],
                "host_event_member": host["member"],
                "delta_seconds_host_minus_attackmate": round(delta, 6),
                "causal": False,
                "ground_truth_match": False,
                "host_event_label": None,
                "selected_as_match": False,
            })
        associations.append({
            "attackmate_event_id": attack["event_id"],
            "record_index": attack["record_index"],
            "action_type": attack["action_type"],
            "attackmate_timestamp_raw": attack["timestamp_raw"],
            "timestamp_basis": basis,
            "timestamp_incompatible_host_event_count": incompatible_count,
            "candidate_status": status,
            "candidate_count": len(candidates),
            "candidate_links_truncated": len(candidates) > MAX_CANDIDATES_PER_COMMAND,
            "candidates": links,
        })

    return {
        "association_version": "cam-lds-temporal-candidates-0.3.0",
        "dataset_id": "cam-lds-v2",
        "source_archive": path.name,
        "source_archive_sha256": archive_sha,
        "source_archive_md5": md5.hexdigest(),
        "scenario_run_group": path.stem,
        "attackmate_ground_truth_sha256": attackmate["ground_truth_sha256"],
        "attackmate_command_start_record_count": len(attack_events),
        "attackmate_timestamp_timezone_counts": dict(sorted(Counter(
            event["timestamp_timezone"] for event in attack_events
        ).items())),
        "time_window_seconds": window_seconds,
        "attacker_host_timezone_offset_hypothesis": timezone_calibration,
        "cross_host_temporal_association_performed": False,
        "cross_host_association_reason": "No verified cross-host clock synchronization or timezone mapping is available.",
        **host_summary,
        "association_counts": dict(sorted(summary_counts.items())),
        "attackmate_records_with_candidate_links": sum(
            value for key, value in summary_counts.items()
            if key in {"one_temporal_candidate", "ambiguous_multiple_temporal_candidates"}
        ),
        "attackmate_records_with_one_candidate": summary_counts["one_temporal_candidate"],
        "attackmate_records_with_ambiguous_candidates": summary_counts["ambiguous_multiple_temporal_candidates"],
        "attackmate_records_unmatched": summary_counts["unmatched"] + summary_counts["unmatched_unparseable_attackmate_timestamp"],
        "temporal_candidate_link_count": total_candidate_links,
        "window_sensitivity": {
            "windows_seconds": list(sensitivity_windows),
            "results": {
                window: {
                    "commands_with_candidates": counts["commands_with_candidates"],
                    "commands_with_one_candidate": counts["commands_with_one_candidate"],
                    "commands_with_multiple_candidates": counts["commands_with_multiple_candidates"],
                    "unmatched_commands": counts["unmatched_commands"],
                    "candidate_links": counts["candidate_links"],
                    "non_causal_time_candidates_only": True,
                    "ground_truth_matches": 0,
                }
                for window, counts in sorted(sensitivity_counts.items(), key=lambda item: int(item[0]))
            },
            "interpretation": "Window sensitivity measures candidate volume and ambiguity only; it does not measure match precision, recall, causality or detection effectiveness.",
        },
        "associations": associations,
        "interpretation_boundary": (
            "All links are time-window candidates only. A unique time match is not a causal "
            "edge or a ground-truth match. AttackMate records contain command-start context "
            "without return code or host identity. Timezone-unspecified AttackMate timestamps "
            "are calibrated only when at least five attacker-host log timestamps show one "
            "consistent UTC offset; otherwise they are compared only against attacker-host logs "
            "that are also timezone-unspecified. No victim/environment cross-host comparison is "
            "performed without verified clock synchronization. Archive path groups are not "
            "independently verified host identities. Any resulting links remain non-causal "
            "time-window candidates. No host event is assigned a malicious/benign label; no "
            "precision, recall, FPR, specificity or detection effectiveness metric is calculated."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--expected-md5", required=True)
    parser.add_argument("--window-seconds", type=float, default=5.0)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = associate_archive(
        args.archive,
        expected_md5=args.expected_md5,
        window_seconds=args.window_seconds,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "association_candidates_built",
        "source_archive": report["source_archive"],
        "attackmate_records": report["attackmate_command_start_record_count"],
        "host_events": report["host_event_count"],
        "candidate_links": report["temporal_candidate_link_count"],
        "unique_candidates": report["attackmate_records_with_one_candidate"],
        "ambiguous_candidates": report["attackmate_records_with_ambiguous_candidates"],
        "unmatched": report["attackmate_records_unmatched"],
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
