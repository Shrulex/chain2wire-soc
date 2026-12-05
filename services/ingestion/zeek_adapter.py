"""Translate Zeek conn.log JSON records into explicit shared events.

Zeek conn.log contains connection metadata; this adapter intentionally does not
invent packet sizes/IAT sequences or infer DoH/HTTP3 from a transport port.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from shared.schemas import (
    ApplicationProtocol,
    TransportProtocol,
    ZeekConnectionEvent,
)


def _optional_float(value: Any) -> float | None:
    if value in (None, "", "-", "(empty)"):
        return None
    return float(value)


def _optional_int(value: Any) -> int | None:
    if value in (None, "", "-", "(empty)"):
        return None
    return int(value)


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

    timestamp = datetime.fromtimestamp(float(record["ts"]), tz=timezone.utc)
    uid = str(record["uid"])
    event_identity = f"{scenario_id}|{uid}|{record['ts']}"
    event_id = "zeek-" + hashlib.sha256(event_identity.encode("utf-8")).hexdigest()[:24]
    service = record.get("service")
    if service in (None, "-", "(empty)"):
        service = None

    return ZeekConnectionEvent(
        event_id=event_id,
        scenario_id=scenario_id,
        timestamp=timestamp,
        evidence_refs=[f"zeek:conn:{uid}"],
        zeek_uid=uid,
        src_ip=record["id.orig_h"],
        src_port=int(record["id.orig_p"]),
        dst_ip=record["id.resp_h"],
        dst_port=int(record["id.resp_p"]),
        transport_protocol=_transport(str(record["proto"])),
        application_protocol=_application(service),
        zeek_service=service,
        duration_seconds=_optional_float(record.get("duration")),
        orig_bytes=_optional_int(record.get("orig_bytes")),
        resp_bytes=_optional_int(record.get("resp_bytes")),
        orig_pkts=_optional_int(record.get("orig_pkts")),
        resp_pkts=_optional_int(record.get("resp_pkts")),
        conn_state=record.get("conn_state"),
    )
