"""Translate Zeek conn.log records into typed, bounded SOC context events.

Zeek conn.log contains connection metadata; this adapter intentionally does not
invent packet sizes/IAT sequences or infer DoH/HTTP3 from a transport port.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from services.ingestion.normalization import (
    MAX_BATCH_BYTES,
    MAX_RECORDS,
    ParseError,
    TelemetryInputError,
    _decompress_gzip_bounded,
    _records_from_text,
)
from shared.schemas import (
    ApplicationProtocol,
    TransportProtocol,
    ZeekConnectionEvent,
)


@dataclass(slots=True)
class ZeekBatchResult:
    detected_format: str
    scenario_id: str
    events: list[ZeekConnectionEvent]
    errors: list[ParseError]
    records_seen: int


def _optional_float(value: Any) -> float | None:
    if value in (None, "", "-", "(empty)"):
        return None
    if isinstance(value, bool):
        raise ValueError("Zeek numeric fields must not be booleans")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Zeek numeric fields must be finite")
    return result


def _optional_int(value: Any) -> int | None:
    if value in (None, "", "-", "(empty)"):
        return None
    if isinstance(value, bool):
        raise ValueError("Zeek integer fields must not be booleans")
    if isinstance(value, float) and not value.is_integer():
        raise ValueError("Zeek integer fields must be whole numbers")
    result = int(value)
    if result < 0:
        raise ValueError("Zeek integer fields must not be negative")
    return result


def _transport(value: str) -> TransportProtocol:
    try:
        return TransportProtocol(value.lower())
    except ValueError:
        return TransportProtocol.UNKNOWN


def _application(service: str | None) -> ApplicationProtocol:
    # Zeek's "dns" service is DNS metadata, not proof of DNS-over-HTTPS.
    if (service or "").lower() == "dns":
        return ApplicationProtocol.DNS
    return ApplicationProtocol.UNKNOWN


def parse_conn_log_record(
    record: dict[str, Any], scenario_id: str
) -> ZeekConnectionEvent:
    required = ("ts", "uid", "id.orig_h", "id.orig_p", "id.resp_h", "id.resp_p", "proto")
    missing = [key for key in required if key not in record]
    if missing:
        raise ValueError(f"Zeek conn record missing required keys: {', '.join(missing)}")

    timestamp_value = record["ts"]
    if isinstance(timestamp_value, bool):
        raise ValueError("Zeek timestamp must not be a boolean")
    timestamp = datetime.fromtimestamp(float(timestamp_value), tz=timezone.utc)
    uid = str(record["uid"]).strip()
    if not uid or len(uid) > 256:
        raise ValueError("Zeek uid must contain 1-256 characters")
    service = record.get("service")
    if service in (None, "-", "(empty)"):
        service = None

    return ZeekConnectionEvent(
        event_id="zeek-" + hashlib.sha256(
            f"{scenario_id}|{uid}|{timestamp.isoformat()}".encode("utf-8")
        ).hexdigest()[:24],
        scenario_id=scenario_id,
        timestamp=timestamp,
        evidence_refs=[f"zeek:conn:{uid}"],
        zeek_uid=uid,
        src_ip=record["id.orig_h"],
        src_port=_optional_int(record["id.orig_p"]),
        dst_ip=record["id.resp_h"],
        dst_port=_optional_int(record["id.resp_p"]),
        transport_protocol=_transport(str(record["proto"])),
        application_protocol=_application(str(service) if service is not None else None),
        zeek_service=str(service)[:128] if service is not None else None,
        duration_seconds=_optional_float(record.get("duration")),
        orig_bytes=_optional_int(record.get("orig_bytes")),
        resp_bytes=_optional_int(record.get("resp_bytes")),
        orig_pkts=_optional_int(record.get("orig_pkts")),
        resp_pkts=_optional_int(record.get("resp_pkts")),
        conn_state=str(record["conn_state"])[:32] if record.get("conn_state") not in (None, "-", "(empty)") else None,
    )


def parse_zeek_conn_batch(
    content: bytes,
    *,
    file_format: str = "auto",
    source_name: str = "zeek-conn.log",
    scenario_id: str | None = None,
) -> ZeekBatchResult:
    """Parse Zeek JSONL/TSV into typed events with stable retry identities."""
    if not isinstance(content, bytes):
        raise TelemetryInputError("Zeek upload must be raw bytes")
    if not content:
        raise TelemetryInputError("Zeek upload is empty")
    if len(content) > MAX_BATCH_BYTES:
        raise TelemetryInputError("upload exceeds the 10 MiB limit")

    normalized_format = file_format.strip().lower()
    if normalized_format not in {"auto", "zeek-jsonl", "zeek-tsv"}:
        raise TelemetryInputError("Zeek adapter accepts auto, zeek-jsonl or zeek-tsv")
    try:
        decoded = _decompress_gzip_bounded(content).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise TelemetryInputError("Zeek input must be UTF-8 JSONL or TSV") from exc

    detected, rows, errors = _records_from_text(decoded, normalized_format)
    if detected not in {"zeek-jsonl", "zeek-tsv"}:
        raise TelemetryInputError("input is not a recognized Zeek conn.log JSONL or TSV file")
    if len(rows) + len(errors) > MAX_RECORDS:
        raise TelemetryInputError(f"upload contains more than {MAX_RECORDS} records")

    safe_source_name = source_name.strip().replace(chr(13), "_").replace(chr(10), "_").replace(chr(9), "_")[:256]
    safe_source_name = safe_source_name or "zeek-conn.log"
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

    batch_sha256 = hashlib.sha256(content).hexdigest()
    batch_id = scenario_id or "ingest-" + hashlib.sha256(
        (safe_source_name + "|" + detected + "|" + batch_sha256).encode("utf-8")
    ).hexdigest()[:20]

    records_seen = len(rows) + len(errors)
    events: list[ZeekConnectionEvent] = []
    for index, row in enumerate(rows):
        try:
            event = parse_conn_log_record(row, batch_id)
            event = event.model_copy(update={
                "event_id": f"live:{batch_sha256}:{index:05d}",
                "evidence_refs": sorted(set(event.evidence_refs + [f"sha256:{batch_sha256}"])),
            })
            events.append(event)
        except (ValueError, TypeError, OverflowError, OSError) as exc:
            errors.append(ParseError(index + 1, str(exc)[:240]))

    return ZeekBatchResult(
        detected_format=detected,
        scenario_id=batch_id,
        events=events,
        errors=errors,
        records_seen=records_seen,
    )
