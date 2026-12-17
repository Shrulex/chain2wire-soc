"""Bounded, privacy-aware adapters for common security telemetry formats.

Raw source lines are not persisted. Each normalized record retains source
identity, a hash, redacted bounded attributes and explicit timestamp quality.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import re
import zlib
from dataclasses import dataclass, field
from defusedxml import ElementTree as SafeET
from datetime import datetime, timezone
from typing import Any

from shared.schemas import SecurityTelemetryEvent

MAX_BATCH_BYTES = 10 * 1024 * 1024
MAX_RECORD_BYTES = 256 * 1024
MAX_RECORDS = 5_000
MAX_ATTRIBUTES = 40
MAX_ATTRIBUTE_CHARS = 512
SUPPORTED_FORMATS = (
    "auto", "json", "jsonl", "ocsf-json", "ecs-json", "gelf-json",
    "suricata-eve-json", "ci-webhook-json", "csv", "tsv",
    "zeek-jsonl", "zeek-tsv", "cef", "syslog-rfc5424", "xml", "pcap",
)
PCAP_MAGIC = {
    bytes.fromhex("a1b2c3d4"), bytes.fromhex("d4c3b2a1"),
    bytes.fromhex("a1b23c4d"), bytes.fromhex("4d3cb2a1"),
    bytes.fromhex("0a0d0d0a"),
}
MAX_PCAP_PACKETS = 50_000
MAX_XML_ELEMENTS = 25_000
CANONICAL_FIELDS = {
    "timestamp", "category", "action", "severity", "outcome", "host_name",
    "user_name", "process_name", "process_id", "parent_process_id",
    "executable", "command_line", "src_ip", "dst_ip", "src_port", "dst_port",
    "protocol", "message", "pr_id", "commit_sha", "build_id", "container_id",
}
ALIASES: dict[str, tuple[str, ...]] = {
    "timestamp": ("@timestamp", "timestamp", "event.created", "event.start", "metadata.event_time", "time", "ts", "datetime", "date", "rt"),
    "category": ("event.category", "category_name", "class_name", "category", "event_type", "eventtype", "type", "sourcetype"),
    "action": ("event.action", "activity_name", "type_name", "action", "act", "activity", "signature", "name", "event_name"),
    "severity": ("event.severity", "severity", "severity_id", "priority", "level", "risk_score"),
    "outcome": ("event.outcome", "outcome", "result", "status", "action_result"),
    "host_name": ("host_name", "host.name", "device.hostname", "device.name", "host", "hostname", "computer", "computer_name", "agent.name", "dvc"),
    "user_name": ("actor.user.name", "user.name", "user", "username", "account", "subject", "TargetUserName", "SubjectUserName", "AccountName"),
    "process_name": ("process.name", "actor.process.name", "process", "process_name", "Image", "ParentImage"),
    "process_id": ("process.pid", "pid", "proc", "process_id", "ProcessID", "ProcessId"),
    "parent_process_id": ("process.parent.pid", "ppid", "parent_pid"),
    "executable": ("process.executable", "exe", "image_path", "file.path"),
    "command_line": ("process.command_line", "command_line", "cmdline", "CommandLine"),
    "src_ip": ("source.ip", "src_endpoint.ip", "src_endpoint.ipv4", "src_ip", "src", "id.orig_h", "IpAddress", "SourceAddress"),
    "dst_ip": ("destination.ip", "dst_endpoint.ip", "dst_endpoint.ipv4", "dest_ip", "dst_ip", "dst", "id.resp_h"),
    "src_port": ("source.port", "src_endpoint.port", "src_port", "id.orig_p", "spt"),
    "dst_port": ("destination.port", "dst_endpoint.port", "dest_port", "id.resp_p", "dpt"),
    "protocol": ("network.transport", "connection_info.protocol_name", "protocol_name", "transport_protocol", "proto", "protocol", "network.protocol"),
    "message": ("message", "msg", "event.original", "description", "reason"),
    "pr_id": ("pr_id", "pull_request.pr_id", "vcs.pull_request_id", "scm.pull_request_id"),
    "commit_sha": ("git.commit.id", "commit.sha", "commit_sha", "vcs.commit.id", "head_sha", "revision.sha"),
    "build_id": ("build.id", "build_id", "ci.build.id", "pipeline.id", "run_id", "buildkite.build_id", "github.run_id"),
    "container_id": ("container.id", "container_id", "docker.container.id", "k8s.container.id", "kubernetes.container.id"),
}
SECRET_KEY = re.compile(
    r"(password|passwd|secret|token|authorization|cookie|api[_-]?key|private[_-]?key|credential|raw_data)",
    re.IGNORECASE,
)
SECRET_VALUE = re.compile(
    r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*|((?:--)?(?:password|passwd|token|secret|api[_-]?key)\b\s*(?:=|:)\s*)[^\s,;]+"
)
CEF_PAIR = re.compile(r"(?:^|\s)([A-Za-z][A-Za-z0-9_.-]*)=")
PR_REPOSITORY_FIELDS = ("repository.full_name", "repo.full_name", "repository", "repo")
PR_NUMBER_FIELDS = ("github.pull_request.number", "pull_request.number", "pr.number", "pr_number")
PROVENANCE_PARENT_KEYS = {
    "github", "git", "vcs", "build", "ci", "pipeline", "buildkite", "container",
    "docker", "k8s", "kubernetes", "pull_request", "pr", "repository", "repo",
    "scm", "commit", "revision",
}
RFC5424 = re.compile(
    r"^<(?P<pri>\d{1,3})>1\s+(?P<ts>\S+)\s+(?P<host>\S+)\s+"
    r"(?P<app>\S+)\s+(?P<proc>\S+)\s+(?P<msgid>\S+)\s+(?P<sd>\S+)(?:\s(?P<msg>.*))?$"
)


@dataclass
class ParseError:
    record_number: int
    message: str


@dataclass
class ParseResult:
    events: list[SecurityTelemetryEvent] = field(default_factory=list)
    errors: list[ParseError] = field(default_factory=list)
    detected_format: str = "unknown"
    records_seen: int = 0


class TelemetryInputError(ValueError):
    """The uploaded batch cannot be parsed safely."""


def _decompress_gzip_bounded(content: bytes) -> bytes:
    """Expand a gzip wrapper without allowing decompression beyond the batch cap."""
    if not content.startswith(bytes.fromhex("1f8b")):
        return content
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(content), mode="rb") as stream:
            expanded = stream.read(MAX_BATCH_BYTES + 1)
    except (OSError, EOFError, zlib.error) as exc:
        raise TelemetryInputError(
            "gzip input is corrupt or truncated; provide a complete gzip stream"
        ) from exc
    if len(expanded) > MAX_BATCH_BYTES:
        raise TelemetryInputError(
            "gzip input expands beyond the 10 MiB decompressed limit"
        )
    if not expanded:
        raise TelemetryInputError("gzip input expands to an empty upload")
    return expanded


def _safe_value(value: Any, limit: int = MAX_ATTRIBUTE_CHARS, depth: int = 0) -> Any:
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        return value if __import__("math").isfinite(value) else "[NON_FINITE_NUMBER]"
    if depth > 4:
        return "[MAX_NESTING]"
    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        for key, nested in list(value.items())[:MAX_ATTRIBUTES]:
            if not SECRET_KEY.search(str(key)):
                clean[str(key)[:80]] = _safe_value(nested, limit, depth + 1)
        return clean
    if isinstance(value, (list, tuple)):
        return [_safe_value(item, limit, depth + 1) for item in list(value)[:MAX_ATTRIBUTES]]
    text = SECRET_VALUE.sub(lambda m: (m.group(1) or m.group(2) or "") + "[REDACTED]", str(value))
    return text[:limit]


def _field(mapping: dict[str, Any], path: str) -> Any:
    # Zeek field names themselves contain dots (for example id.orig_h).
    if path in mapping:
        return mapping[path]
    current: Any = mapping
    for part in path.split("."):
        if not isinstance(current, dict):
            return None
        if part in current:
            current = current[part]
            continue
        keys = {str(key).casefold(): key for key in current}
        key = keys.get(part.casefold())
        if key is None:
            return None
        current = current[key]
    return current


def _pick(record: dict[str, Any], target: str, custom: dict[str, str]) -> Any:
    if target in custom:
        return _field(record, custom[target])
    for name in ALIASES.get(target, (target,)):
        value = _field(record, name)
        if value not in (None, "", "-", "(empty)"):
            return value
    return None


def _timestamp(value: Any) -> tuple[datetime, str]:
    if value in (None, "", "-", "(empty)"):
        return datetime.now(timezone.utc), "ingest_time"
    if isinstance(value, bool):
        raise ValueError("timestamp must not be a boolean")
    if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", value.strip())):
        number = float(value)
        if abs(number) > 100_000_000_000:
            number /= 1000.0
        return datetime.fromtimestamp(number, tz=timezone.utc), "source"
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return parsed.replace(tzinfo=timezone.utc), "assumed_utc"
    return parsed.astimezone(timezone.utc), "source"


def _severity(value: Any) -> int | None:
    if value in (None, "", "-", "(empty)"):
        return None
    names = {"low": 2, "medium": 5, "moderate": 5, "high": 8, "critical": 10, "info": 1, "informational": 1}
    try:
        if isinstance(value, str) and value.strip().lower() in names:
            return names[value.strip().lower()]
        return max(0, min(10, int(float(value))))
    except (TypeError, ValueError, OverflowError):
        return None


def _outcome(value: Any) -> str:
    text = str(value or "").strip().lower()
    if text in {"success", "succeeded", "allowed", "accepted", "ok", "true"}:
        return "success"
    if text in {"failure", "failed", "denied", "blocked", "error", "false"}:
        return "failure"
    return "unknown"


def _int_or_none(value: Any) -> int | None:
    if value in (None, "", "-", "(empty)") or isinstance(value, bool):
        return None
    try:
        result = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if 0 <= result <= 2_147_483_647 else None


def _port_or_none(value: Any) -> int | None:
    number = _int_or_none(value)
    return number if number is not None and 1 <= number <= 65535 else None


def _ip_or_none(value: Any) -> str | None:
    if value in (None, "", "-", "(empty)"):
        return None
    text = str(value).strip()
    if len(text) > 64:
        return None
    try:
        from ipaddress import ip_address
        return str(ip_address(text))
    except ValueError:
        return None


def _cef_record(line: str) -> dict[str, Any]:
    if not line.startswith("CEF:"):
        raise ValueError("CEF line must begin with CEF:")
    parts = line.split("|", 7)
    if len(parts) < 7:
        raise ValueError("CEF header must contain version, vendor, product, device version, signature, name and severity")
    result: dict[str, Any] = {
        "cef_version": parts[0].removeprefix("CEF:"),
        "device_vendor": parts[1], "device_product": parts[2],
        "device_version": parts[3], "signature_id": parts[4],
        "name": parts[5], "severity": parts[6],
    }
    extension = parts[7] if len(parts) == 8 else ""
    matches = list(CEF_PAIR.finditer(extension))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(extension)
        result[match.group(1)] = extension[match.end():end].strip()
    result["message"] = result.get("msg") or result.get("message") or result.get("name")
    result["category"] = "network" if any(key in result for key in ("src", "dst", "spt", "dpt")) else "unknown"
    return result


def _syslog_record(line: str) -> dict[str, Any]:
    match = RFC5424.match(line.strip())
    if not match:
        raise ValueError("only RFC5424 syslog records are supported; expected '<PRI>1 ...'")
    item = match.groupdict()
    priority = int(item["pri"])
    if not 0 <= priority <= 191:
        raise ValueError("RFC5424 priority must be between 0 and 191")
    facility, severity = divmod(priority, 8)
    return {
        "timestamp": item["ts"], "host_name": item["host"],
        "process_name": item["app"],
        "process_id": item["proc"] if item["proc"] != "-" else None,
        "severity": 7 - severity, "category": "syslog",
        "action": item["msgid"], "message": item["msg"],
        "syslog_facility": facility, "structured_data_present": item["sd"] != "-",
    }


def _gelf_record(record: dict[str, Any]) -> dict[str, Any]:
    """Map one GELF 1.0/1.1 JSON message to the normalized event vocabulary."""
    if str(record.get("version", "")) not in {"1.0", "1.1"}:
        raise ValueError("GELF version must be 1.0 or 1.1")
    if not isinstance(record.get("host"), str) or not record["host"].strip():
        raise ValueError("GELF host must be a non-empty string")
    if not isinstance(record.get("short_message"), str) or not record["short_message"].strip():
        raise ValueError("GELF short_message must be a non-empty string")
    level_map = {0: 10, 1: 9, 2: 10, 3: 8, 4: 6, 5: 4, 6: 2, 7: 1}
    try:
        level = level_map.get(int(record.get("level"))) if record.get("level") is not None else None
    except (TypeError, ValueError, OverflowError):
        level = None
    extra = {
        str(key)[1:]: value for key, value in record.items()
        if str(key).startswith("_") and len(str(key)) > 1
    }
    return {
        "timestamp": record.get("timestamp"),
        "host_name": record.get("host"),
        "message": record.get("short_message") or record.get("full_message"),
        "severity": level,
        "category": record.get("_category") or "application",
        "action": record.get("_action") or record.get("_facility"),
        "user": record.get("_user_name") or record.get("_user"),
        "process_name": record.get("_process_name") or record.get("_application"),
        "src_ip": record.get("_src_ip") or record.get("_source_ip"),
        "dst_ip": record.get("_dst_ip") or record.get("_destination_ip"),
        "src_port": record.get("_src_port"),
        "dst_port": record.get("_dst_port"),
        "protocol": record.get("_protocol"),
        "gelf_fields": extra,
    }


def _ecs_record(record: dict[str, Any]) -> dict[str, Any]:
    """Flatten common ECS nested fields while preserving unknown source context."""
    result = dict(record)
    event = record.get("event") if isinstance(record.get("event"), dict) else {}
    source = record.get("source") if isinstance(record.get("source"), dict) else {}
    destination = record.get("destination") if isinstance(record.get("destination"), dict) else {}
    host = record.get("host") if isinstance(record.get("host"), dict) else {}
    user = record.get("user") if isinstance(record.get("user"), dict) else {}
    process = record.get("process") if isinstance(record.get("process"), dict) else {}
    network = record.get("network") if isinstance(record.get("network"), dict) else {}
    container = record.get("container") if isinstance(record.get("container"), dict) else {}
    category = event.get("category")
    if isinstance(category, list):
        category = next((item for item in category if isinstance(item, str) and item.strip()), "unknown")
    result["event"] = {**event, "category": category} if event else {}
    result.update({
        "timestamp": record.get("@timestamp") or event.get("created") or event.get("start"),
        "category": category or "unknown",
        "action": event.get("action"),
        "severity": event.get("severity", event.get("risk_score")),
        "outcome": event.get("outcome"),
        "host_name": host.get("name"),
        "user_name": user.get("name"),
        "process_name": process.get("name"),
        "process_id": process.get("pid"),
        "parent_process_id": (process.get("parent") or {}).get("pid") if isinstance(process.get("parent"), dict) else None,
        "executable": process.get("executable"),
        "command_line": process.get("command_line"),
        "src_ip": source.get("ip"),
        "dst_ip": destination.get("ip"),
        "src_port": source.get("port"),
        "dst_port": destination.get("port"),
        "protocol": network.get("transport") or network.get("protocol"),
        "container_id": container.get("id"),
        "message": record.get("message") or event.get("reason"),
    })
    return result


def _suricata_record(record: dict[str, Any]) -> dict[str, Any]:
    """Map a Suricata EVE JSON event to common telemetry fields."""
    alert = record.get("alert") if isinstance(record.get("alert"), dict) else {}
    severity_code = alert.get("severity")
    severity = {1: "high", 2: "medium", 3: "low"}.get(severity_code)
    if severity is None and severity_code not in (None, ""):
        severity = severity_code
    event_type = str(record.get("event_type") or "suricata")
    signature = alert.get("signature") or alert.get("category") or event_type
    return {
        **record,
        "timestamp": record.get("timestamp"),
        "category": "network" if event_type in {"alert", "flow", "dns", "http", "tls", "fileinfo"} else event_type,
        "action": signature,
        "severity": severity,
        "outcome": "failure" if event_type == "alert" else "unknown",
        "src_ip": record.get("src_ip"),
        "dst_ip": record.get("dest_ip") or record.get("dst_ip"),
        "src_port": record.get("src_port"),
        "dst_port": record.get("dest_port") or record.get("dst_port"),
        "protocol": record.get("proto") or record.get("app_proto"),
        "message": signature,
        "suricata_event_type": event_type,
    }


def _ci_webhook_record(record: dict[str, Any]) -> dict[str, Any]:
    """Normalize GitHub-style push, pull_request, workflow_run and deployment webhooks."""
    run = record.get("workflow_run") if isinstance(record.get("workflow_run"), dict) else {}
    pull_request = record.get("pull_request") if isinstance(record.get("pull_request"), dict) else {}
    repository = record.get("repository") if isinstance(record.get("repository"), dict) else {}
    head_commit = record.get("head_commit") if isinstance(record.get("head_commit"), dict) else {}
    deployment = record.get("deployment") if isinstance(record.get("deployment"), dict) else {}
    commits = record.get("commits") if isinstance(record.get("commits"), list) else []
    first_commit = commits[0] if commits and isinstance(commits[0], dict) else {}
    pr_head = pull_request.get("head") if isinstance(pull_request.get("head"), dict) else {}
    check_suite = record.get("check_suite") if isinstance(record.get("check_suite"), dict) else {}
    deploy_payload = deployment.get("payload") if isinstance(deployment.get("payload"), dict) else {}
    commit_sha = (
        run.get("head_sha") or pr_head.get("sha") or record.get("after")
        or head_commit.get("id") or first_commit.get("id")
    )
    conclusion = run.get("conclusion") or record.get("conclusion")
    action = record.get("action") or run.get("event") or record.get("ref") or record.get("ref_type") or "webhook"
    outcome = (
        "failure" if str(conclusion).lower() in {"failure", "timed_out", "cancelled", "startup_failure", "action_required"}
        else "success" if str(conclusion).lower() in {"success", "neutral", "skipped"}
        else "unknown"
    )
    build_id = run.get("id") or record.get("run_id") or check_suite.get("id")
    container_id = deployment.get("sha") or deploy_payload.get("image_digest")
    message = (
        str(run.get("name") or run.get("workflow_id") or "workflow") + ": " + str(conclusion)
        if run or conclusion
        else str(head_commit.get("message") or first_commit.get("message") or action)
    )
    return {
        **record,
        "timestamp": run.get("updated_at") or run.get("created_at") or pull_request.get("updated_at") or head_commit.get("timestamp") or record.get("created_at"),
        "category": "ci_cd",
        "action": action,
        "severity": "high" if outcome == "failure" else "low" if outcome == "success" else "unknown",
        "outcome": outcome,
        "message": message,
        "repository": repository.get("full_name") or record.get("repository"),
        "pr_number": pull_request.get("number"),
        "commit_sha": commit_sha,
        "build_id": build_id,
        "container_id": container_id,
        "ci_provider": "github",
        "ci_workflow": run.get("name") or run.get("path"),
        "ci_ref": run.get("head_branch") or record.get("ref"),
        "ci_conclusion": conclusion,
    }


def _xml_local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _xml_child(element: Any, name: str) -> Any | None:
    for child in list(element):
        if _xml_local_name(child.tag).casefold() == name.casefold():
            return child
    return None


def _xml_child_text(element: Any, name: str) -> str | None:
    child = _xml_child(element, name)
    if child is None or child.text is None:
        return None
    value = child.text.strip()
    return value or None


def _xml_element_value(element: Any, depth: int = 0) -> Any:
    """Create a bounded mapping for a generic XML element without entity expansion."""
    if depth > 12:
        raise ValueError("XML nesting exceeds the 12-level import limit")
    result: dict[str, Any] = {
        "@" + str(key): str(value)[:MAX_ATTRIBUTE_CHARS]
        for key, value in list(element.attrib.items())[:MAX_ATTRIBUTES]
    }
    for child in list(element):
        key = _xml_local_name(child.tag)[:80]
        value = _xml_element_value(child, depth + 1)
        if key in result:
            previous = result[key]
            if not isinstance(previous, list):
                result[key] = [previous]
            if len(result[key]) < MAX_ATTRIBUTES:
                result[key].append(value)
        else:
            result[key] = value
    text_value = (element.text or "").strip()
    if text_value:
        if result:
            result["_text"] = text_value[:MAX_ATTRIBUTE_CHARS]
        else:
            return text_value[:MAX_ATTRIBUTE_CHARS]
    return result


def _windows_event_record(event: Any) -> dict[str, Any]:
    system = _xml_child(event, "System")
    event_data = _xml_child(event, "EventData")
    if system is None:
        return _xml_element_value(event)
    provider = _xml_child(system, "Provider")
    time_created = _xml_child(system, "TimeCreated")
    execution = _xml_child(system, "Execution")
    security = _xml_child(system, "Security")
    event_id = _xml_child_text(system, "EventID")
    level_text = _xml_child_text(system, "Level")
    level_map = {"1": 10, "2": 8, "3": 5, "4": 2, "5": 1}
    data: dict[str, Any] = {}
    if event_data is not None:
        for index, item in enumerate(list(event_data), 1):
            name = item.attrib.get("Name") or f"EventData{index}"
            value = (item.text or "").strip()
            if name in data:
                previous = data[name]
                data[name] = previous + [value] if isinstance(previous, list) else [previous, value]
            else:
                data[name] = value
    rendering = _xml_child(event, "RenderingInfo")
    rendered_message = _xml_child_text(rendering, "Message") if rendering is not None else None
    return {
        "timestamp": time_created.attrib.get("SystemTime") if time_created is not None else None,
        "host_name": _xml_child_text(system, "Computer"),
        "category": "authentication" if event_id in {"4624", "4625"} else "windows_event",
        "action": event_id,
        "severity": level_map.get(level_text) if level_text is not None else None,
        "outcome": "failure" if event_id == "4625" else "success" if event_id == "4624" else "unknown",
        "user_name": (
            data.get("TargetUserName") or data.get("SubjectUserName")
            or (security.attrib.get("UserID") if security is not None else None)
        ),
        "process_id": (
            execution.attrib.get("ProcessID") if execution is not None else None
        ) or data.get("ProcessId"),
        "src_ip": data.get("IpAddress") or data.get("SourceAddress"),
        "message": rendered_message or f"Windows event {event_id or 'unknown'}",
        "windows_event_id": event_id,
        "provider_name": provider.attrib.get("Name") if provider is not None else None,
        "log_channel": _xml_child_text(system, "Channel"),
        "event_record_id": _xml_child_text(system, "EventRecordID"),
        "event_data": data,
        **data,
    }


def _records_from_xml(text: str) -> tuple[list[dict[str, Any]], list[ParseError]]:
    try:
        root = SafeET.fromstring(text)
    except Exception as exc:
        raise TelemetryInputError(
            "XML could not be parsed safely; DTDs, entities and malformed documents are rejected"
        ) from exc
    events: list[Any] = []
    element_count = 0
    for item in root.iter():
        element_count += 1
        if element_count > MAX_XML_ELEMENTS:
            raise TelemetryInputError(f"XML contains more than {MAX_XML_ELEMENTS} elements")
        if _xml_local_name(item.tag).casefold() == "event":
            events.append(item)
    if not events:
        return [_xml_element_value(root)], []
    rows: list[dict[str, Any]] = []
    errors: list[ParseError] = []
    for record_number, element in enumerate(events, 1):
        try:
            rows.append(_windows_event_record(element))
        except (ValueError, TypeError, OverflowError) as exc:
            errors.append(ParseError(record_number, str(exc)[:240]))
    return rows, errors


def _records_from_pcap(content: bytes) -> tuple[list[dict[str, Any]], list[ParseError]]:
    """Stream PCAP/PCAPNG and retain only bounded IPv4/IPv6 flow metadata."""
    if len(content) < 24 or content[:4] not in PCAP_MAGIC:
        raise TelemetryInputError("PCAP/PCAPNG header is missing, truncated or unrecognized")
    try:
        from scapy.layers.inet import IP, TCP, UDP
        from scapy.layers.inet6 import IPv6
        from scapy.utils import PcapReader
    except ImportError as exc:
        raise TelemetryInputError(
            "PCAP import requires Scapy; install the local service dependencies with: pip install -e '.[service]'"
        ) from exc

    flows: dict[tuple[Any, ...], dict[str, Any]] = {}
    packet_count = 0
    reader = None
    try:
        reader = PcapReader(io.BytesIO(content))
        for packet in reader:
            packet_count += 1
            if packet_count > MAX_PCAP_PACKETS:
                raise TelemetryInputError(
                    f"PCAP exceeds the {MAX_PCAP_PACKETS}-packet processing limit"
                )
            if IP in packet:
                ip_layer = packet[IP]
                source_ip, destination_ip, ip_version = str(ip_layer.src), str(ip_layer.dst), 4
                ip_protocol = str(ip_layer.proto)
            elif IPv6 in packet:
                ip_layer = packet[IPv6]
                source_ip, destination_ip, ip_version = str(ip_layer.src), str(ip_layer.dst), 6
                ip_protocol = str(ip_layer.nh)
            else:
                continue

            if TCP in packet:
                transport = packet[TCP]
                source_port, destination_port, protocol = int(transport.sport), int(transport.dport), "tcp"
                tcp_flags = int(transport.flags)
            elif UDP in packet:
                transport = packet[UDP]
                source_port, destination_port, protocol = int(transport.sport), int(transport.dport), "udp"
                tcp_flags = 0
            else:
                source_port = destination_port = None
                protocol, tcp_flags = f"ip-{ip_protocol}", 0

            source_endpoint = (source_ip, source_port or 0)
            destination_endpoint = (destination_ip, destination_port or 0)
            endpoints = tuple(sorted((source_endpoint, destination_endpoint)))
            key = (ip_version, protocol, endpoints[0], endpoints[1])
            try:
                timestamp = float(packet.time)
            except (TypeError, ValueError, OverflowError):
                continue
            if not math.isfinite(timestamp) or timestamp < 0:
                continue
            packet_bytes = int(len(packet))
            flow = flows.get(key)
            if flow is None:
                if len(flows) >= MAX_RECORDS:
                    raise TelemetryInputError(
                        f"PCAP contains more than {MAX_RECORDS} unique network flows"
                    )
                first_is_endpoint_a = source_endpoint == endpoints[0]
                flow = {
                    "timestamp": datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(),
                    "first_packet_time": timestamp,
                    "last_packet_time": timestamp,
                    "first_direction_endpoint_a": first_is_endpoint_a,
                    "category": "network",
                    "action": "flow_summary",
                    "src_ip": source_ip,
                    "dst_ip": destination_ip,
                    "src_port": source_port,
                    "dst_port": destination_port,
                    "protocol": protocol,
                    "ip_version": ip_version,
                    "packet_count": 0,
                    "bytes_total": 0,
                    "bytes_forward": 0,
                    "bytes_reverse": 0,
                    "tcp_flags_union": 0,
                }
                flows[key] = flow
            flow["packet_count"] += 1
            flow["bytes_total"] += packet_bytes
            flow["last_packet_time"] = max(flow["last_packet_time"], timestamp)
            same_direction = (
                source_endpoint == endpoints[0]
            ) == flow["first_direction_endpoint_a"]
            direction = "bytes_forward" if same_direction else "bytes_reverse"
            flow[direction] += packet_bytes
            flow["tcp_flags_union"] |= tcp_flags
    except TelemetryInputError:
        raise
    except Exception as exc:
        raise TelemetryInputError(
            "PCAP/PCAPNG stream is malformed, truncated or contains an unsupported capture block"
        ) from exc
    finally:
        if reader is not None:
            reader.close()

    if packet_count == 0:
        raise TelemetryInputError("PCAP/PCAPNG contains no readable packets")
    if not flows:
        raise TelemetryInputError("PCAP/PCAPNG contains no supported IPv4/IPv6 packets")

    rows: list[dict[str, Any]] = []
    for flow in flows.values():
        first = flow.pop("first_packet_time")
        last = flow.pop("last_packet_time")
        flow.pop("first_direction_endpoint_a")
        flow["duration_seconds"] = max(0.0, last - first)
        rows.append(flow)
    return rows, []


def _zeek_tsv(text: str) -> tuple[list[dict[str, Any]], list[ParseError]]:
    fields: list[str] | None = None
    separator = "\t"
    rows: list[dict[str, Any]] = []
    errors: list[ParseError] = []
    record_number = 0
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line:
            continue
        if line.startswith("#separator"):
            marker = line.partition(" ")[2].strip()
            if marker:
                decoded = bytes(marker, "utf-8").decode("unicode_escape")
                if len(decoded) != 1:
                    raise TelemetryInputError(f"Zeek separator at line {line_number} is invalid")
                separator = decoded
            continue
        if line.startswith("#fields"):
            fields = line.split(separator)[1:]
            continue
        if line.startswith("#") or fields is None:
            continue
        record_number += 1
        if len(line.encode("utf-8")) > MAX_RECORD_BYTES:
            errors.append(ParseError(record_number, "record exceeds the 256 KiB limit"))
            continue
        try:
            values = next(csv.reader([line], delimiter=separator, escapechar="\\"))
            if len(values) != len(fields):
                raise ValueError(f"expected {len(fields)} fields but found {len(values)}")
            rows.append(dict(zip(fields, values)))
        except (csv.Error, ValueError):
            errors.append(ParseError(record_number, "malformed Zeek TSV row; field count or escaping is invalid"))
    if fields is None:
        raise TelemetryInputError("Zeek TSV is missing its #fields header")
    return rows, errors

def _records_from_text(text: str, file_format: str) -> tuple[str, list[dict[str, Any]], list[ParseError]]:
    records: list[dict[str, Any]] = []
    errors: list[ParseError] = []
    detected = file_format
    csv_delimiter = "\t" if file_format == "tsv" else ","

    if file_format == "jsonl":
        first_json = next((line.strip() for line in text.splitlines() if line.strip()), "")
        try:
            sample = json.loads(first_json)
            if isinstance(sample, dict) and "version" in sample and "short_message" in sample and "host" in sample:
                detected = "gelf-json"
            elif isinstance(sample, dict) and {"uid", "id.orig_h", "id.resp_h", "proto"}.issubset(sample):
                detected = "zeek-jsonl"
            elif isinstance(sample, dict) and "event" in sample and "host" in sample and "@timestamp" in sample:
                detected = "ecs-json"
            elif isinstance(sample, dict) and "event_type" in sample and ("flow_id" in sample or "alert" in sample or "proto" in sample) and ("src_ip" in sample or "dest_ip" in sample or "dst_ip" in sample):
                detected = "suricata-eve-json"
            elif isinstance(sample, dict) and any(key in sample for key in ("workflow_run", "pull_request", "head_commit")):
                detected = "ci-webhook-json"
            elif isinstance(sample, dict) and "class_uid" in sample:
                detected = "ocsf-json"
        except json.JSONDecodeError:
            detected = "jsonl"

    if file_format == "auto":
        first = next((line.lstrip() for line in text.splitlines() if line.strip()), "")
        if first.startswith("#separator") or first.startswith("#fields"):
            detected = "zeek-tsv"
        elif first.startswith("CEF:"):
            detected = "cef"
        elif first.startswith("<") and RFC5424.match(first):
            detected = "syslog-rfc5424"
        elif first.startswith("<") and RFC5424.match(first):
            detected = "syslog-rfc5424"
        elif first.startswith("<"):
            detected = "xml"
        elif first.startswith("{") or first.startswith("["):
            detected = "jsonl"
            try:
                sample = json.loads(text)
                if isinstance(sample, (dict, list)):
                    detected = "json"
                    candidates = sample if isinstance(sample, list) else [sample]
                    if any(isinstance(item, dict) and "version" in item and "short_message" in item and "host" in item for item in candidates):
                        detected = "gelf-json"
                    elif isinstance(sample, dict) and {"uid", "id.orig_h", "id.resp_h", "proto"}.issubset(sample):
                        detected = "zeek-jsonl"
                    elif (isinstance(sample, dict) and "class_uid" in sample) or (
                        isinstance(sample, list) and any(isinstance(item, dict) and "class_uid" in item for item in sample)
                    ):
                        detected = "ocsf-json"
                    elif isinstance(sample, dict) and "event" in sample and "host" in sample and "@timestamp" in sample:
                        detected = "ecs-json"
                    elif isinstance(sample, dict) and "event_type" in sample and ("flow_id" in sample or "alert" in sample or "proto" in sample) and ("src_ip" in sample or "dest_ip" in sample or "dst_ip" in sample):
                        detected = "suricata-eve-json"
                    elif isinstance(sample, dict) and any(key in sample for key in ("workflow_run", "pull_request", "head_commit")):
                        detected = "ci-webhook-json"
            except json.JSONDecodeError:
                try:
                    sample = json.loads(first)
                    if isinstance(sample, dict) and "version" in sample and "short_message" in sample and "host" in sample:
                        detected = "gelf-json"
                    elif isinstance(sample, dict) and {"uid", "id.orig_h", "id.resp_h", "proto"}.issubset(sample):
                        detected = "zeek-jsonl"
                    elif isinstance(sample, dict) and "event" in sample and "host" in sample and "@timestamp" in sample:
                        detected = "ecs-json"
                    elif isinstance(sample, dict) and "event_type" in sample and ("flow_id" in sample or "alert" in sample or "proto" in sample) and ("src_ip" in sample or "dest_ip" in sample or "dst_ip" in sample):
                        detected = "suricata-eve-json"
                    elif isinstance(sample, dict) and any(key in sample for key in ("workflow_run", "pull_request", "head_commit")):
                        detected = "ci-webhook-json"
                except json.JSONDecodeError:
                    detected = "jsonl"
        else:
            try:
                dialect = csv.Sniffer().sniff(text[:8192], delimiters=",\t;")
                csv_delimiter = dialect.delimiter
                detected = "tsv" if dialect.delimiter == "\t" else "csv"
            except csv.Error:
                detected = "jsonl"

    if detected == "zeek-tsv":
        zeek_rows, zeek_errors = _zeek_tsv(text)
        return detected, zeek_rows, zeek_errors
    if detected == "xml":
        xml_rows, xml_errors = _records_from_xml(text)
        return detected, xml_rows, xml_errors
    if detected == "gelf-json":
        try:
            parsed = json.loads(text)
            items = parsed if isinstance(parsed, list) else [parsed]
        except json.JSONDecodeError:
            items = []
            for line_number, line in enumerate(text.splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    errors.append(ParseError(line_number, "invalid GELF JSON object"))
        for record_number, item in enumerate(items, 1):
            try:
                if not isinstance(item, dict):
                    raise ValueError("GELF records must be JSON objects")
                records.append(_gelf_record(item))
            except (ValueError, TypeError) as exc:
                errors.append(ParseError(record_number, str(exc)[:240]))
        return detected, records, errors
    if detected in {"json", "jsonl", "ocsf-json", "ecs-json", "suricata-eve-json", "ci-webhook-json", "zeek-jsonl"}:
        def adapt(item: dict[str, Any]) -> dict[str, Any]:
            if detected == "ecs-json":
                return _ecs_record(item)
            if detected == "suricata-eve-json":
                return _suricata_record(item)
            if detected == "ci-webhook-json":
                return _ci_webhook_record(item)
            return item

        # Structured documents may be a JSON object/array. EVE exports may
        # alternatively be one JSON event per line; accept both losslessly.
        if detected in {"json", "ocsf-json", "ecs-json", "suricata-eve-json", "ci-webhook-json"}:
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                if detected in {"json", "ocsf-json"}:
                    raise TelemetryInputError("invalid JSON document; use JSONL for one-object-per-line input")
                parsed = None
            if parsed is not None:
                items = parsed if isinstance(parsed, list) else [parsed]
                for item in items:
                    if isinstance(item, dict):
                        records.append(adapt(item))
                    else:
                        errors.append(ParseError(len(records) + len(errors) + 1, "JSON array entries must be objects"))
                return detected, records, errors

        for line_number, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if len(line.encode("utf-8")) > MAX_RECORD_BYTES:
                errors.append(ParseError(line_number, "record exceeds the 256 KiB limit"))
                continue
            try:
                item = json.loads(line)
                if not isinstance(item, dict):
                    raise ValueError("JSON record must be an object")
                records.append(adapt(item))
            except (json.JSONDecodeError, ValueError, TypeError):
                errors.append(ParseError(line_number, "invalid JSON object or schema adapter input"))
        return detected, records, errors
    if detected in {"csv", "tsv"}:
        reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=csv_delimiter)
        if not reader.fieldnames or not any(name and name.strip() for name in reader.fieldnames):
            raise TelemetryInputError(f"{detected.upper()} input requires a header row")
        headers = [name.strip() for name in reader.fieldnames if name is not None]
        folded_headers = [name.casefold() for name in headers]
        if len(headers) != len(reader.fieldnames) or len(set(folded_headers)) != len(folded_headers):
            raise TelemetryInputError("CSV/TSV header names must be non-empty and unique")
        for record_number, row in enumerate(reader, 1):
            if not row or not any(value not in (None, "") for value in row.values()):
                continue
            if None in row:
                errors.append(ParseError(record_number, "row contains more values than the header; extra columns were rejected"))
                continue
            missing = [key for key, value in row.items() if value is None]
            if missing:
                errors.append(ParseError(record_number, "row contains missing trailing values; missing fields were treated as absent"))
            records.append({key.strip(): value for key, value in row.items() if key and value is not None})
        return detected, records, errors
    if detected in {"cef", "syslog-rfc5424"}:
        parser = _cef_record if detected == "cef" else _syslog_record
        for line_number, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    records.append(parser(line))
                except ValueError as exc:
                    errors.append(ParseError(line_number, str(exc)))
        return detected, records, errors
    raise TelemetryInputError(f"unsupported format: {detected}")


def _validate_ocsf_base(record: dict[str, Any]) -> None:
    """Validate required OCSF Base Event attributes (not class-specific conformance)."""
    for field_name in ("class_uid", "category_uid", "activity_id", "severity_id"):
        value = record.get(field_name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"OCSF requires a non-negative integer '{field_name}'")
    if record.get("time") in (None, ""):
        raise ValueError("OCSF requires the source event 'time' field")
    if not isinstance(record.get("metadata"), dict):
        raise ValueError("OCSF requires 'metadata' to be an object")


def _ocsf_severity(record: dict[str, Any]) -> int | None:
    label = record.get("severity")
    if label not in (None, ""):
        parsed = _severity(label)
        if parsed is not None:
            return parsed
    severity_id = record.get("severity_id")
    if isinstance(severity_id, bool):
        return None
    return {0: None, 1: 1, 2: 2, 3: 5, 4: 8, 5: 9, 6: 10, 99: None}.get(severity_id)


def _pr_identifier(record: dict[str, Any], mapping: dict[str, str]) -> str | None:
    """Return a PR key in the same owner/repo#pr-N form as the GitHub webhook."""
    explicit = _pick(record, "pr_id", mapping)
    if explicit not in (None, "", "-", "(empty)"):
        return _provenance_identifier(explicit, "pr_id")

    repository = next(
        (
            _field(record, path)
            for path in PR_REPOSITORY_FIELDS
            if isinstance(_field(record, path), (str, int))
            and not isinstance(_field(record, path), bool)
            and str(_field(record, path)).strip()
        ),
        None,
    )
    number = next(
        (
            _field(record, path)
            for path in PR_NUMBER_FIELDS
            if isinstance(_field(record, path), (str, int))
            and not isinstance(_field(record, path), bool)
            and str(_field(record, path)).strip()
        ),
        None,
    )
    if repository is None or number is None:
        return None
    repo_key = _provenance_identifier(repository, "repository")
    pr_number = _provenance_identifier(number, "pr_number")
    if repo_key is None or pr_number is None:
        return None
    if not pr_number.lower().startswith("pr-"):
        pr_number = "pr-" + pr_number
    return f"{repo_key}#{pr_number}"


def _provenance_identifier(value: Any, field_name: str) -> str | None:
    """Normalize one explicit linkage key without inferring it from context."""
    if value in (None, "", "-", "(empty)"):
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"{field_name} must be a string or integer identifier")
    normalized = str(value).strip()
    if not normalized:
        return None
    if len(normalized) > 256:
        raise ValueError(f"{field_name} exceeds 256 characters")
    if any(ord(character) < 32 or ord(character) == 127 for character in normalized):
        raise ValueError(f"{field_name} contains control characters")
    return normalized


def _normalize_record(
    raw: dict[str, Any], *, raw_bytes: bytes, source_name: str,
    source_format: str, scenario_id: str, mapping: dict[str, str], record_ordinal: int,
) -> SecurityTelemetryEvent:
    if source_format == "ocsf-json":
        _validate_ocsf_base(raw)
    timestamp, timestamp_quality = _timestamp(_pick(raw, "timestamp", mapping))
    category = str(_pick(raw, "category", mapping) or "unknown").strip().lower()[:64] or "unknown"
    action = _pick(raw, "action", mapping)
    message_value = _pick(raw, "message", mapping)
    src_value, dst_value = _pick(raw, "src_ip", mapping), _pick(raw, "dst_ip", mapping)
    src_ip, dst_ip = _ip_or_none(src_value), _ip_or_none(dst_value)

    attributes: dict[str, Any] = {}
    aliases = {alias.casefold() for values in ALIASES.values() for alias in values}
    for key, value in raw.items():
        if len(attributes) >= MAX_ATTRIBUTES:
            break
        if SECRET_KEY.search(str(key)) or value is None:
            continue
        mapped_roots = {source_path.split(".", 1)[0].casefold() for source_path in mapping.values()}
        if (
            str(key).casefold() in aliases
            or str(key).casefold() in PROVENANCE_PARENT_KEYS
            or str(key).casefold() in mapped_roots
            or key in mapping.values()
        ):
            continue
        attributes[str(key)[:80]] = _safe_value(value)
    if src_value is not None and src_ip is None:
        attributes["source_ip_unparsed"] = _safe_value(src_value)
    if dst_value is not None and dst_ip is None:
        attributes["destination_ip_unparsed"] = _safe_value(dst_value)

    digest = hashlib.sha256(raw_bytes).hexdigest()
    identity = hashlib.sha256((source_name + "\0" + scenario_id + "\0" + digest + "\0" + str(record_ordinal)).encode("utf-8")).hexdigest()[:32]
    host, user = _pick(raw, "host_name", mapping), _pick(raw, "user_name", mapping)
    process, protocol = _pick(raw, "process_name", mapping), _pick(raw, "protocol", mapping)
    executable, command = _pick(raw, "executable", mapping), _pick(raw, "command_line", mapping)
    provenance = {
        "pr_id": _pr_identifier(raw, mapping),
        **{
            name: _provenance_identifier(_pick(raw, name, mapping), name)
            for name in ("commit_sha", "build_id", "container_id")
        },
    }
    return SecurityTelemetryEvent(
        **provenance,
        event_id="telemetry-" + identity,
        scenario_id=scenario_id,
        timestamp=timestamp,
        evidence_refs=[f"sha256:{digest}"],
        source_name=source_name[:256],
        source_format=source_format,
        canonical_record_sha256=digest,
        timestamp_quality=timestamp_quality,
        category=category,
        action=str(action)[:256] if action is not None else None,
        severity=(
            _severity(_pick(raw, "severity", mapping))
            if "severity" in mapping or source_format != "ocsf-json"
            else _ocsf_severity(raw)
        ),
        outcome=_outcome(_pick(raw, "outcome", mapping)),
        host_name=str(host)[:256] if host is not None else None,
        user_name=str(user)[:256] if user is not None else None,
        process_name=str(process)[:256] if process is not None else None,
        process_id=_int_or_none(_pick(raw, "process_id", mapping)),
        parent_process_id=_int_or_none(_pick(raw, "parent_process_id", mapping)),
        executable=str(executable)[:1024] if executable is not None else None,
        command_line=_safe_value(command, 2000) if command is not None else None,
        src_ip=src_ip, dst_ip=dst_ip,
        src_port=_port_or_none(_pick(raw, "src_port", mapping)),
        dst_port=_port_or_none(_pick(raw, "dst_port", mapping)),
        protocol=str(protocol)[:64].lower() if protocol is not None else None,
        message=_safe_value(message_value, 4000) if message_value is not None else None,
        attributes=attributes,
    )


def normalize_batch(
    content: bytes | str, *, file_format: str = "auto",
    source_name: str = "uploaded-telemetry", scenario_id: str | None = None,
    field_mapping: dict[str, str] | None = None,
) -> ParseResult:
    """Parse a bounded upload and normalize each usable record independently."""
    raw_content = content.encode("utf-8") if isinstance(content, str) else bytes(content)
    if not raw_content:
        raise TelemetryInputError("upload is empty")
    if len(raw_content) > MAX_BATCH_BYTES:
        raise TelemetryInputError("upload exceeds the 10 MiB limit")
    normalized_format = file_format.strip().lower()
    if normalized_format not in SUPPORTED_FORMATS:
        raise TelemetryInputError(f"unsupported format '{file_format}'; supported formats: {', '.join(SUPPORTED_FORMATS)}")
    mapping = field_mapping or {}
    invalid_targets = sorted(set(mapping) - CANONICAL_FIELDS)
    if invalid_targets:
        raise TelemetryInputError("unsupported field mapping targets: " + ", ".join(invalid_targets))
    for target, path in mapping.items():
        if not isinstance(path, str) or not path.strip() or len(path) > 256:
            raise TelemetryInputError(f"field mapping for {target} must be a non-empty source field path")

    parse_content = _decompress_gzip_bounded(raw_content)
    # Preserve the underlying text format hint in names such as events.jsonl.gz.
    # JSON plus a trailing newline is valid JSON too, so content-only detection
    # cannot distinguish a one-record JSONL file from a JSON document.
    source_hint = source_name.strip().casefold()
    if source_hint.endswith(".gz"):
        source_hint = source_hint[:-3]
    if normalized_format == "auto" and source_hint.endswith((".jsonl", ".ndjson")):
        normalized_format = "jsonl"

    is_pcap = parse_content[:4] in PCAP_MAGIC
    if normalized_format == "pcap" or (normalized_format == "auto" and is_pcap):
        detected = "pcap"
        rows, errors = _records_from_pcap(parse_content)
    else:
        if normalized_format == "pcap":
            raise TelemetryInputError("PCAP/PCAPNG header is missing, truncated or unrecognized")
        try:
            text = parse_content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise TelemetryInputError(
                "input must be UTF-8 text or a supported PCAP/PCAPNG capture"
            ) from exc
        detected, rows, errors = _records_from_text(text, normalized_format)
    if len(rows) > MAX_RECORDS:
        raise TelemetryInputError(f"upload contains more than {MAX_RECORDS} records")
    safe_source_name = re.sub(r"[\r\n\t]", "_", source_name).strip()[:256] or "uploaded-telemetry"
    if scenario_id is not None:
        if not isinstance(scenario_id, str):
            raise TelemetryInputError("scenario_id must be a string")
        scenario_id = scenario_id.strip()
        if not scenario_id:
            raise TelemetryInputError("scenario_id must not be empty")
        if len(scenario_id) > 128:
            raise TelemetryInputError("scenario_id exceeds 128 characters")
        if any(ord(character) < 32 or ord(character) == 127 for character in scenario_id):
            raise TelemetryInputError("scenario_id contains control characters")
    batch_fingerprint = hashlib.sha256(raw_content).hexdigest()
    batch_id = scenario_id or "ingest-" + hashlib.sha256((safe_source_name + "|" + detected + "|" + batch_fingerprint).encode("utf-8")).hexdigest()[:20]
    result = ParseResult(detected_format=detected, errors=errors, records_seen=len(rows) + len(errors))
    for index, row in enumerate(rows, 1):
        try:
            encoded = json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if len(encoded) > MAX_RECORD_BYTES:
                raise ValueError("record exceeds the 256 KiB limit")
            result.events.append(_normalize_record(
                row, raw_bytes=encoded, source_name=safe_source_name,
                source_format=detected, scenario_id=batch_id, mapping=mapping,
                record_ordinal=index,
            ))
        except (ValueError, TypeError, OverflowError) as exc:
            result.errors.append(ParseError(index, str(exc)[:240]))
    if not result.events and not result.errors:
        raise TelemetryInputError("no telemetry records were found")
    return result
