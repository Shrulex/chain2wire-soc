from datetime import datetime, timezone

from services.ingestion.zeek_adapter import parse_conn_log_record
from shared.schemas import ApplicationProtocol, TransportProtocol


def test_zeek_conn_record_maps_transport_without_guessing_doh():
    event = parse_conn_log_record(
        {
            "ts": 1796428800.0,
            "uid": "C2WZE001",
            "id.orig_h": "192.0.2.10",
            "id.orig_p": 51000,
            "id.resp_h": "198.51.100.53",
            "id.resp_p": 443,
            "proto": "tcp",
            "service": "-",
            "duration": "1.25",
            "orig_bytes": 100,
            "resp_bytes": 200,
            "orig_pkts": 2,
            "resp_pkts": 3,
            "conn_state": "SF",
        },
        scenario_id="zeek-test",
    )

    assert event.transport_protocol == TransportProtocol.TCP
    assert event.application_protocol == ApplicationProtocol.UNKNOWN
    assert event.dst_port == 443
    assert event.duration_seconds == 1.25


def test_zeek_dns_service_maps_to_dns_not_doh():
    event = parse_conn_log_record(
        {
            "ts": 1796428800.0,
            "uid": "C2WZE002",
            "id.orig_h": "192.0.2.10",
            "id.orig_p": 53000,
            "id.resp_h": "198.51.100.53",
            "id.resp_p": 53,
            "proto": "udp",
            "service": "dns",
            "duration": "-",
            "orig_bytes": 50,
            "resp_bytes": 80,
            "conn_state": "SF",
        },
        scenario_id="zeek-test",
    )

    assert event.transport_protocol == TransportProtocol.UDP
    assert event.application_protocol == ApplicationProtocol.DNS
    assert event.duration_seconds is None


def test_zeek_event_ids_are_deterministic_for_same_record():
    record = {
        "ts": 1796428800.0,
        "uid": "C2WZE003",
        "id.orig_h": "192.0.2.10",
        "id.orig_p": 53000,
        "id.resp_h": "198.51.100.53",
        "id.resp_p": 53,
        "proto": "udp",
    }
    first = parse_conn_log_record(record, "scenario")
    second = parse_conn_log_record(record, "scenario")

    assert first.event_id == second.event_id
