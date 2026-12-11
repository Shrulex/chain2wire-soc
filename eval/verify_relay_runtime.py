"""Verify the live Redpanda -> SOC relay path using the real Compose services.

This test uses only fixed synthetic records and a local disposable broker.
It never creates incidents, executes packages, or contacts external APIs.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from kafka import KafkaConsumer, KafkaProducer

from shared.schemas import (
    BuildScenarioEvent,
    FlowDriftObservation,
    PullRequestEvent,
    ZeekConnectionEvent,
)

INGESTION_URL = "http://127.0.0.1:8001"
SOC_URL = "http://127.0.0.1:8002"
KAFKA_BOOTSTRAP = "127.0.0.1:19092"
RELAY_GROUP = "chain2wire-soc-relay-v1"
DLQ_TOPIC = "chain2wire.soc.quarantine"
SCENARIO = "relay-live-runtime-smoke"
FIXED_TIME = datetime(2026, 12, 11, 7, 0, 0, tzinfo=timezone.utc)


def _http_json(url: str, payload: dict[str, Any] | None = None) -> Any:
    data = None if payload is None else json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="GET" if data is None else "POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def _wait_http(url: str, timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    last_error = "not attempted"
    while time.monotonic() < deadline:
        try:
            result = _http_json(url)
            if isinstance(result, dict) and result.get("status") == "ok":
                return
            last_error = f"unexpected health response: {result!r}"
        except Exception as exc:
            last_error = type(exc).__name__
        time.sleep(1)
    raise RuntimeError(f"service did not become healthy: {url} ({last_error})")


def _soc_rows(record_ids: list[str]) -> list[tuple[str, str, str]]:
    ids_json = json.dumps(record_ids)
    sql = (
        "import json,sqlite3; "
        f"ids=json.loads({ids_json!r}); "
        "db=sqlite3.connect('/app/data/soc.sqlite3'); "
        "marks=','.join('?' for _ in ids); "
        "rows=db.execute('SELECT record_id,record_type,scenario_id FROM records "
        "WHERE record_id IN ('+marks+')', ids).fetchall(); "
        "print(json.dumps(rows))"
    )
    result = subprocess.run(
        [
            "docker", "compose", "--profile", "full-lab",
            "exec", "-T", "soc-api", "python", "-c", sql,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=20,
    )
    return [tuple(row) for row in json.loads(result.stdout)]


def _wait_records(expected: dict[str, str], timeout: float = 45.0) -> list[tuple[str, str, str]]:
    deadline = time.monotonic() + timeout
    ids = list(expected)
    last_rows: list[tuple[str, str, str]] = []
    while time.monotonic() < deadline:
        last_rows = _soc_rows(ids)
        found = {row[0]: row[1] for row in last_rows}
        if all(found.get(record_id) == record_type for record_id, record_type in expected.items()):
            return last_rows
        time.sleep(1)
    raise RuntimeError(f"relay did not persist all expected records; found={last_rows!r}")


def _group_committed_offset(topic: str, partition: int) -> int | None:
    """Read the relay group's committed offset without joining/rebalancing it."""
    result = subprocess.run(
        [
            "docker", "compose", "--profile", "full-lab",
            "exec", "-T", "redpanda", "rpk", "group", "describe", RELAY_GROUP,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )
    for line in result.stdout.splitlines():
        columns = line.split()
        if (
            len(columns) >= 3
            and columns[0] == topic
            and columns[1].isdigit()
            and int(columns[1]) == partition
        ):
            try:
                return int(columns[2])
            except ValueError:
                return None
    return None


def _wait_group_offset(topic: str, partition: int, minimum: int, timeout: float = 30.0) -> int:
    deadline = time.monotonic() + timeout
    last_offset: int | None = None
    while time.monotonic() < deadline:
        last_offset = _group_committed_offset(topic, partition)
        if last_offset is not None and last_offset >= minimum:
            return last_offset
        time.sleep(0.5)
    raise RuntimeError(
        f"relay consumer group did not commit {topic}[{partition}] offset >= {minimum}; last={last_offset}"
    )


def _events() -> list[tuple[str, Any, str]]:
    return [
        (
            "pr.events",
            PullRequestEvent(
                event_id="relay-runtime-pr-001",
                schema_version="0.1.0",
                scenario_id=SCENARIO,
                timestamp=FIXED_TIME,
                evidence_refs=["runtime-smoke:pr"],
                pr_id="chain2wire/runtime-smoke#910",
                repository="chain2wire/runtime-smoke",
                pr_number=910,
                action="opened",
                head_sha="a" * 40,
                base_sha="b" * 40,
            ),
            "pull_request",
        ),
        (
            "build.events",
            BuildScenarioEvent(
                event_id="relay-runtime-build-001",
                schema_version="0.1.0",
                scenario_id=SCENARIO,
                timestamp=FIXED_TIME,
                evidence_refs=["runtime-smoke:build"],
                pr_id="chain2wire/runtime-smoke#910",
                commit_sha="a" * 40,
                build_id="runtime-smoke-build-001",
                container_id="runtime-smoke-container-001",
                repository="chain2wire/runtime-smoke",
                package_manager="npm",
                scenario_kind="benign",
                package_name="synthetic-runtime-smoke",
                package_version="0.0.1",
            ),
            "build_scenario",
        ),
        (
            "zeek.flows",
            ZeekConnectionEvent(
                event_id="relay-runtime-zeek-001",
                schema_version="0.1.0",
                scenario_id=SCENARIO,
                timestamp=FIXED_TIME,
                evidence_refs=["runtime-smoke:zeek"],
                pr_id="chain2wire/runtime-smoke#910",
                commit_sha="a" * 40,
                build_id="runtime-smoke-build-001",
                container_id="runtime-smoke-container-001",
                zeek_uid="C2WRELAYSMOKE001",
                src_ip="192.0.2.10",
                src_port=53000,
                dst_ip="198.51.100.20",
                dst_port=443,
                transport_protocol="tcp",
                application_protocol="https",
                zeek_service="ssl",
                duration_seconds=1.25,
                orig_bytes=512,
                resp_bytes=2048,
                orig_pkts=4,
                resp_pkts=5,
                conn_state="SF",
            ),
            "zeek_connection",
        ),
        (
            "wire.drift",
            FlowDriftObservation(
                event_id="relay-runtime-drift-001",
                schema_version="0.1.0",
                scenario_id=SCENARIO,
                timestamp=FIXED_TIME,
                evidence_refs=["runtime-smoke:drift"],
                window_id="runtime-smoke-window-001",
                sample_count=100,
                feature_names=["mean_packet_bytes", "p95_iat_ms"],
                drift_features=["mean_packet_bytes"],
                feature_p_values={
                    "mean_packet_bytes": 0.001,
                    "p95_iat_ms": 0.5,
                },
                family_alpha=0.01,
                per_feature_alpha=0.005,
                dataset_id="synthetic-runtime-smoke",
                payload_bytes_used=False,
                attack_labels_present=False,
                online_model_adaptation=False,
            ),
            "flow_drift_observation",
        ),
    ]


def run() -> None:
    _wait_http(INGESTION_URL + "/healthz")
    _wait_http(SOC_URL + "/healthz")

    expected: dict[str, str] = {}
    event_payloads: dict[str, tuple[str, dict[str, Any]]] = {}
    for topic, event, record_type in _events():
        payload = event.model_dump(mode="json")
        response = _http_json(INGESTION_URL + "/api/v1/events", payload)
        if response.get("delivery_status") != "published" or not response.get("stored"):
            raise AssertionError(f"{topic} was not durably published: {response!r}")
        expected[event.event_id] = record_type
        event_payloads[event.event_id] = (topic, payload)

    outbox = _http_json(INGESTION_URL + "/api/v1/outbox/status")
    if outbox.get("pending") != 0:
        raise AssertionError(f"ingestion outbox still has pending events: {outbox!r}")

    rows = _wait_records(expected)
    if len(rows) != len(expected):
        raise AssertionError(f"unexpected SOC record count: {rows!r}")

    drift = _http_json(SOC_URL + "/api/v1/telemetry/flow-drift")
    drift_ids = {item.get("record_id") for item in drift if isinstance(item, dict)}
    if "relay-runtime-drift-001" not in drift_ids:
        raise AssertionError("relayed drift context is not visible through the drift endpoint")

    incidents = _http_json(SOC_URL + "/api/v1/incidents")
    if incidents != []:
        raise AssertionError(
            "raw PR/build/Zeek/drift source events must not create incidents by themselves"
        )

    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        acks="all",
        retries=3,
        max_in_flight_requests_per_connection=1,
    )
    try:
        topic, duplicate_payload = event_payloads["relay-runtime-pr-001"]
        duplicate_value = json.dumps(
            duplicate_payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        duplicate_meta = producer.send(
            topic,
            key=b"relay-runtime-pr-001",
            value=duplicate_value,
        ).get(timeout=15)
        duplicate_offset = _wait_group_offset(
            topic,
            duplicate_meta.partition,
            duplicate_meta.offset + 1,
        )
        rows_after_replay = _soc_rows(list(expected))
        pr_rows = [row for row in rows_after_replay if row[0] == "relay-runtime-pr-001"]
        if len(pr_rows) != 1:
            raise AssertionError(f"replayed message was not idempotent: {pr_rows!r}")
    finally:
        producer.close(timeout=10)

    poison_id = "relay-runtime-poison-001"
    sentinel = "RAW_PAYLOAD_MUST_NOT_ENTER_QUARANTINE"
    poison_payload = {
        "event_id": poison_id,
        "event_type": "pull_request",
        "scenario_id": SCENARIO,
        "pr_id": "chain2wire/runtime-smoke#911",
        "repository": "chain2wire/runtime-smoke",
        "pr_number": 911,
        "action": "opened",
        "head_sha": "c" * 40,
        "base_sha": "d" * 40,
        "untrusted_extra_field": sentinel,
    }
    poison_value = json.dumps(
        poison_payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        acks="all",
        retries=3,
        max_in_flight_requests_per_connection=1,
    )
    try:
        poison_meta = producer.send(
            "pr.events",
            key=poison_id.encode("utf-8"),
            value=poison_value,
        ).get(timeout=15)
    finally:
        producer.close(timeout=10)

    poison_offset = _wait_group_offset(
        "pr.events",
        poison_meta.partition,
        poison_meta.offset + 1,
    )

    quarantine_consumer = KafkaConsumer(
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        group_id="chain2wire-relay-runtime-smoke-" + uuid4().hex,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=1000,
    )
    try:
        quarantine_consumer.subscribe([DLQ_TOPIC])
        deadline = time.monotonic() + 20
        quarantine_envelope: dict[str, Any] | None = None
        unexpected_event_ids: list[str] = []
        while time.monotonic() < deadline and quarantine_envelope is None:
            for messages in quarantine_consumer.poll(timeout_ms=1000).values():
                for message in messages:
                    envelope = json.loads(message.value)
                    if envelope.get("event_id") == poison_id:
                        quarantine_envelope = envelope
                    elif envelope.get("event_id"):
                        unexpected_event_ids.append(str(envelope["event_id"]))
        if quarantine_envelope is None:
            raise RuntimeError(
                f"poison record was not found in quarantine; other IDs={unexpected_event_ids!r}"
            )
        if unexpected_event_ids:
            raise AssertionError(
                f"valid replay or other message was unexpectedly quarantined: {unexpected_event_ids!r}"
            )
        if sentinel in json.dumps(quarantine_envelope):
            raise AssertionError("quarantine copied raw untrusted payload data")
        if quarantine_envelope.get("payload_sha256") != hashlib.sha256(poison_value).hexdigest():
            raise AssertionError("quarantine payload digest does not match the source record")
        if quarantine_envelope.get("payload_bytes") != len(poison_value):
            raise AssertionError("quarantine payload byte count is incorrect")
        if quarantine_envelope.get("source_topic") != "pr.events":
            raise AssertionError("quarantine lost source topic metadata")
        if quarantine_envelope.get("source_offset") != poison_meta.offset:
            raise AssertionError("quarantine lost source offset metadata")
        if "schema validation failed" not in quarantine_envelope.get("failure_reason", ""):
            raise AssertionError("quarantine does not record the schema-validation failure")
    finally:
        quarantine_consumer.close()

    print(
        json.dumps(
            {
                "status": "passed",
                "broker": "Redpanda v26.3.2",
                "events_published_and_stored": expected,
                "soc_records": len(rows),
                "drift_is_context_only": True,
                "incidents_created_from_source_events": len(incidents),
                "duplicate_topic": topic,
                "duplicate_record_id": "relay-runtime-pr-001",
                "duplicate_committed_offset": duplicate_offset,
                "poison_event_id": poison_id,
                "poison_committed_offset": poison_offset,
                "quarantine_payload_redacted": True,
                "quarantine_metadata_verified": True,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    run()
