import gzip
import json

import pytest

from services.ingestion.normalization import TelemetryInputError
from services.ingestion.zeek_adapter import parse_zeek_conn_batch


def _zeek_record(uid="C417"):
    return {
        "ts": 1797760800.0,
        "uid": uid,
        "id.orig_h": "192.0.2.10",
        "id.orig_p": 53000,
        "id.resp_h": "198.51.100.20",
        "id.resp_p": 443,
        "proto": "tcp",
        "service": "ssl",
        "duration": 1.25,
        "orig_bytes": 1200,
        "resp_bytes": 4500,
        "orig_pkts": 8,
        "resp_pkts": 10,
        "conn_state": "SF",
    }


def test_zeek_jsonl_becomes_typed_context_with_stable_file_retry_identity():
    raw = (json.dumps(_zeek_record()) + "\n").encode()
    first = parse_zeek_conn_batch(
        raw, file_format="zeek-jsonl", source_name="conn.log",
        scenario_id="investigation-417",
    )
    replay = parse_zeek_conn_batch(
        raw, file_format="zeek-jsonl", source_name="conn.log",
        scenario_id="investigation-417",
    )

    assert first.detected_format == "zeek-jsonl"
    assert first.scenario_id == "investigation-417"
    assert first.records_seen == 1
    assert first.errors == []
    assert len(first.events) == 1
    event = first.events[0]
    assert event.event_type == "zeek_connection"
    assert event.zeek_uid == "C417"
    assert event.transport_protocol == "tcp"
    assert event.application_protocol == "unknown"
    assert str(event.src_ip) == "192.0.2.10"
    assert event.dst_port == 443
    assert event.event_id == replay.events[0].event_id
    assert f"sha256:{__import__('hashlib').sha256(raw).hexdigest()}" in event.evidence_refs


def test_zeek_tsv_and_gzip_are_supported_with_row_level_errors():
    text = (
        "#separator \\x09\n"
        "#fields\tts\tuid\tid.orig_h\tid.orig_p\tid.resp_h\tid.resp_p\tproto\tservice\n"
        "1797760800.0\tC417\t192.0.2.10\t53000\t198.51.100.20\t443\ttcp\tssl\n"
        "bad-row\ttoo-few\n"
    )
    raw = gzip.compress(text.encode())
    parsed = parse_zeek_conn_batch(raw, file_format="auto", source_name="conn.log.gz")

    assert parsed.detected_format == "zeek-tsv"
    assert len(parsed.events) == 1
    assert parsed.events[0].zeek_uid == "C417"
    assert len(parsed.errors) == 1
    assert parsed.records_seen == 2


def test_zeek_adapter_rejects_non_zeek_and_invalid_scope():
    with pytest.raises(TelemetryInputError, match="not a recognized Zeek"):
        parse_zeek_conn_batch(
            b'{"event":{"category":"authentication"}}',
            file_format="auto",
        )
    with pytest.raises(TelemetryInputError, match="scenario_id"):
        parse_zeek_conn_batch(
            (json.dumps(_zeek_record()) + "\n").encode(),
            file_format="zeek-jsonl",
            scenario_id="bad\nscenario",
        )


def test_zeek_adapter_rejects_boolean_numeric_fields():
    invalid = _zeek_record()
    invalid["id.orig_p"] = True
    parsed = parse_zeek_conn_batch(
        (json.dumps(invalid) + "\n").encode(),
        file_format="zeek-jsonl",
    )
    assert parsed.events == []
    assert len(parsed.errors) == 1
    assert parsed.records_seen == 1
    assert "booleans" in parsed.errors[0].message
