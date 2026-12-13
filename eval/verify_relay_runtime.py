"""Verify real Zeek telemetry and typed regression events through the live relay.

The test imports one trace-derived Zeek connection record from official Zeek
project documentation. Other typed messages exercise relay idempotency and
quarantine mechanics only; they are not attack or detection benchmarks.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from kafka import KafkaConsumer, KafkaProducer

from shared.kafka_security import kafka_client_security_options
from shared.schemas import (
    BuildScenarioEvent,
    FlowDriftObservation,
    PullRequestEvent,
    SigmaRuleMatchEvent,
    ZeekConnectionEvent,
)

INGESTION_URL = "http://127.0.0.1:8001"
SOC_URL = "http://127.0.0.1:8002"
KAFKA_BOOTSTRAP = "127.0.0.1:19092"
RELAY_GROUP = "chain2wire-soc-relay-v1"
DLQ_TOPIC = "chain2wire.soc.quarantine"
SCENARIO = "relay-live-runtime-smoke"
FIXED_TIME = datetime(2026, 12, 11, 7, 0, 0, tzinfo=timezone.utc)


def _api_bearer_token(url: str, method: str) -> str:
    """Select the least-privilege token for the target API and HTTP method."""
    if url.startswith(INGESTION_URL + "/"):
        variable = "INGEST_API_TOKEN"
    elif url.startswith(SOC_URL + "/"):
        variable = "SOC_API_TOKEN" if method.upper() not in {"GET", "HEAD"} else "SOC_API_READ_TOKEN"
    else:
        raise RuntimeError("refusing to attach a service credential to an unknown API origin")

    token = os.getenv(variable)
    if not token:
        raise RuntimeError(f"{variable} is required by the relay runtime verifier")
    return token


def _http_json(url: str, payload: dict[str, Any] | None = None) -> Any:
    data = None if payload is None else json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    method = "GET" if data is None else "POST"
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": "Bearer " + _api_bearer_token(url, method),
        },
        method=method,
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        raw = response.read()
        return json.loads(raw) if raw else None



def _http_bytes(url: str, body: bytes, headers: dict[str, str]) -> Any:
    request_headers = {
        "Content-Type": "application/x-ndjson",
        "Accept": "application/json",
        "Authorization": "Bearer " + _api_bearer_token(url, "POST"),
        **headers,
    }
    request = urllib.request.Request(
        url,
        data=body,
        headers=request_headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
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
        "import json,os; from sqlcipher3 import dbapi2 as sqlite3; "
        f"ids=json.loads({ids_json!r}); "
        "db=sqlite3.connect('/app/data/soc.sqlite3'); "
        "key=os.environ['SOC_DATABASE_ENCRYPTION_KEY']; "
        "db.execute(\"PRAGMA key = \\\"x'\" + key + \"'\\\"\"); "
        "db.execute('PRAGMA cipher_memory_security=ON'); "
        "db.execute('SELECT count(*) FROM sqlite_master').fetchone(); "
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


def _wait_service_unavailable(url: str, timeout: float = 20.0) -> None:
    """Confirm a stopped API no longer answers its health endpoint."""
    deadline = time.monotonic() + timeout
    last_status: int | None = None
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                last_status = int(response.status)
        except urllib.error.HTTPError as exc:
            last_status = int(exc.code)
            if last_status >= 500:
                return
        except (urllib.error.URLError, TimeoutError, OSError):
            return
        time.sleep(0.5)
    raise RuntimeError(
        f"service remained reachable after stop: {url} (HTTP {last_status})"
    )


def _wait_relay_retry_log(
    topic: str,
    partition: int,
    offset: int,
    timeout: float = 25.0,
) -> str:
    """Wait for the relay to log a retry of this exact failed SOC delivery."""
    expected = f"topic={topic} partition={partition} offset={offset}"
    deadline = time.monotonic() + timeout
    last_logs = ""
    while time.monotonic() < deadline:
        result = subprocess.run(
            [
                "docker", "compose", "--profile", "full-lab",
                "logs", "--no-color", "--since", "90s", "soc-relay",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        last_logs = result.stdout
        if (
            expected in last_logs
            and "not acknowledged; retrying" in last_logs
            and "error_type=RetryableDeliveryError" in last_logs
        ):
            return expected
        time.sleep(0.5)
    raise RuntimeError(
        f"relay did not log retry of {expected}; recent log tail={last_logs[-1200:]!r}"
    )


def _compose_service(action: str, service: str) -> None:
    if action not in {"start", "stop"} or service not in {"soc-api"}:
        raise ValueError("unsupported runtime service lifecycle operation")
    subprocess.run(
        ["docker", "compose", "--profile", "full-lab", action, service],
        check=True,
        capture_output=True,
        text=True,
        timeout=45,
    )


def _group_committed_offset(topic: str, partition: int) -> int | None:
    """Read the relay group's committed offset without joining/rebalancing it."""
    result = subprocess.run(
        [
            "docker", "compose", "--profile", "full-lab",
            "exec", "-T", "redpanda", "rpk", "group", "describe", RELAY_GROUP,
            "-X", "brokers=127.0.0.1:9092",
            "-X", "tls.enabled=true",
            "-X", "tls.ca=/etc/redpanda/certs/ca.crt",
            "-X", "tls.cert=/etc/redpanda/certs/test.crt",
            "-X", "tls.key=/etc/redpanda/certs/test.key",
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


# One trace-derived record transcribed from the official Zeek conn.log docs.
# It was generated by processing the tmi1.pcap trace. It is parser/transport
# integration evidence only, not labelled or used for detection metrics.
# Source: https://github.com/zeek/zeek-docs/blob/master/logs/conn.rst#L204-L205
REAL_ZEEK_TRACE_RECORD = {
    "ts": 1591367999.430166,
    "uid": "C5bLoe2Mvxqhawzqqd",
    "id.orig_h": "192.168.4.76",
    "id.orig_p": 46378,
    "id.resp_h": "31.3.245.133",
    "id.resp_p": 80,
    "proto": "tcp",
    "service": "http",
    "duration": 0.25411510467529297,
    "orig_bytes": 77,
    "resp_bytes": 295,
    "conn_state": "SF",
}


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


def _verify_soc_api_outage_recovery() -> dict[str, Any]:
    """Stop the SOC API and prove a failed relay delivery is retried after recovery."""
    outage_id = "relay-runtime-soc-outage-recovery-001"
    # The full-lab topics use three partitions and source keys are hashed. Do
    # not assume partition 0 contains a committed PR event: select a partition
    # that the relay has actually advanced, then pin the outage record to it.
    source_partition: int | None = None
    committed_before: int | None = None
    for candidate_partition in range(3):
        candidate_offset = _group_committed_offset("pr.events", candidate_partition)
        if candidate_offset is not None:
            source_partition = candidate_partition
            committed_before = candidate_offset
            break
    if source_partition is None or committed_before is None:
        raise AssertionError("relay consumer group has no committed pr.events offset on any partition")

    outage_event = PullRequestEvent(
        event_id=outage_id,
        schema_version="0.1.0",
        scenario_id=SCENARIO,
        timestamp=FIXED_TIME,
        evidence_refs=["runtime-smoke:soc-outage-recovery"],
        pr_id="chain2wire/runtime-smoke#912",
        repository="chain2wire/runtime-smoke",
        pr_number=912,
        action="opened",
        head_sha="e" * 40,
        base_sha="f" * 40,
    )

    _compose_service("stop", "soc-api")
    try:
        _wait_service_unavailable(SOC_URL + "/healthz")
        outage_producer = KafkaProducer(
            bootstrap_servers=[KAFKA_BOOTSTRAP],
            **kafka_client_security_options([KAFKA_BOOTSTRAP]),
            acks="all",
            retries=3,
            max_in_flight_requests_per_connection=1,
        )
        try:
            outage_meta = outage_producer.send(
                "pr.events",
                partition=source_partition,
                key=outage_id.encode("utf-8"),
                value=json.dumps(
                    outage_event.model_dump(mode="json"),
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode("utf-8"),
            ).get(timeout=15)
        finally:
            outage_producer.close(timeout=10)

        if outage_meta.partition != source_partition:
            raise AssertionError(
                f"outage event went to unexpected partition {outage_meta.partition}"
            )
        if outage_meta.offset != committed_before:
            raise AssertionError(
                "test expected the next pr.events message at the existing committed offset: "
                f"committed={committed_before} message={outage_meta.offset}"
            )

        retry_log_evidence = _wait_relay_retry_log(
            "pr.events", outage_meta.partition, outage_meta.offset
        )
        committed_during = _group_committed_offset(
            "pr.events", outage_meta.partition
        )
        if committed_during != committed_before:
            raise AssertionError(
                "relay source offset changed while SOC API was unavailable: "
                f"before={committed_before} during={committed_during} "
                f"failed_message={outage_meta.offset}"
            )
    finally:
        # Even a failed assertion must not leave the dependent API stopped.
        _compose_service("start", "soc-api")
        _wait_http(SOC_URL + "/healthz", timeout=90.0)

    recovered_rows = _wait_records({outage_id: "pull_request"}, timeout=60.0)
    outage_committed = _wait_group_offset(
        "pr.events", source_partition, outage_meta.offset + 1, timeout=45.0
    )
    recovered_matches = [row for row in recovered_rows if row[0] == outage_id]
    if len(recovered_matches) != 1:
        raise AssertionError(
            f"recovered SOC API persisted outage event more than once: {recovered_matches!r}"
        )
    exact_rows = _soc_rows([outage_id])
    if len([row for row in exact_rows if row[0] == outage_id]) != 1:
        raise AssertionError("outage recovery did not leave exactly one SOC evidence record")

    incidents_after_recovery = _http_json(SOC_URL + "/api/v1/incidents")
    if incidents_after_recovery != []:
        raise AssertionError("source-only recovery event unexpectedly created a SOC incident")

    return {
        "event_id": outage_id,
        "source_topic": "pr.events",
        "source_partition": outage_meta.partition,
        "source_offset": outage_meta.offset,
        "committed_before_outage": committed_before,
        "committed_during_outage": committed_during,
        "committed_after_recovery": outage_committed,
        "retry_log_verified": retry_log_evidence,
        "soc_record_persisted_exactly_once": len(recovered_matches) == 1,
        "incidents_after_recovery": len(incidents_after_recovery),
    }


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

    # Import a genuine Zeek trace-derived record through the new multi-format
    # upload API, then verify it travels through outbox -> Redpanda -> relay.
    zeek_payload = (
        json.dumps(REAL_ZEEK_TRACE_RECORD, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    zeek_headers = {
        "X-Source-Format": "zeek-jsonl",
        "X-Source-Name": "zeek-doc-tmi1-trace",
    }
    zeek_ingest = _http_bytes(
        INGESTION_URL + "/api/v1/ingest",
        zeek_payload,
        zeek_headers,
    )
    if (
        zeek_ingest.get("accepted") != 1
        or zeek_ingest.get("inserted") != 1
        or zeek_ingest.get("published_now") != 1
        or zeek_ingest.get("delivery_status") != "published"
    ):
        raise AssertionError(f"trace-derived Zeek row was not published: {zeek_ingest!r}")

    telemetry_deadline = time.monotonic() + 45.0
    real_telemetry: dict[str, Any] | None = None
    while time.monotonic() < telemetry_deadline:
        items = _http_json(SOC_URL + "/api/v1/telemetry/events?limit=100")
        candidates = [
            item for item in items
            if isinstance(item, dict)
            and item.get("details", {}).get("source_name") == "zeek-doc-tmi1-trace"
        ]
        if candidates:
            real_telemetry = candidates[0]
            break
        time.sleep(1)
    if real_telemetry is None:
        raise AssertionError("trace-derived Zeek telemetry did not reach the SOC context feed")

    real_details = real_telemetry.get("details", {})
    if (
        real_telemetry.get("record_type") != "security_telemetry"
        or real_details.get("source_ip") != "192.168.4.76"
        or real_details.get("destination_ip") != "31.3.245.133"
        or real_details.get("destination_port") != 80
        or real_details.get("protocol") != "tcp"
        or real_details.get("timestamp_quality") != "source"
    ):
        raise AssertionError(f"normalized Zeek telemetry was changed incorrectly: {real_telemetry!r}")

    real_telemetry_id = real_telemetry["record_id"]
    expected[real_telemetry_id] = "security_telemetry"
    rows = _wait_records(expected)
    if len(rows) != len(expected):
        raise AssertionError(f"unexpected SOC record count: {rows!r}")

    # Re-uploading the identical source file must be idempotent even though
    # source timestamps are absent in other allowed source formats.
    zeek_replay = _http_bytes(
        INGESTION_URL + "/api/v1/ingest",
        zeek_payload,
        zeek_headers,
    )
    if (
        zeek_replay.get("inserted") != 0
        or zeek_replay.get("duplicates") != 1
        or zeek_replay.get("pending_outbox") != 0
    ):
        raise AssertionError(f"trace-derived input replay was not idempotent: {zeek_replay!r}")

    drift = _http_json(SOC_URL + "/api/v1/telemetry/flow-drift")
    drift_ids = {item.get("record_id") for item in drift if isinstance(item, dict)}
    if "relay-runtime-drift-001" not in drift_ids:
        raise AssertionError("relayed drift context is not visible through the drift endpoint")

    incidents = _http_json(SOC_URL + "/api/v1/incidents")
    if incidents != []:
        raise AssertionError(
            "raw PR/build/Zeek/drift and trace-derived telemetry must not create incidents by themselves"
        )

    producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        **kafka_client_security_options([KAFKA_BOOTSTRAP]),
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

    outage_recovery = _verify_soc_api_outage_recovery()

    # Exercise the dedicated Sigma-derived-evidence topic under the
    # runtime-test mTLS identity. This fixture validates transport and policy
    # plumbing only; it is not a detection benchmark or maliciousness label.
    sigma_event = SigmaRuleMatchEvent(
        event_id="relay-runtime-sigma-match-001",
        alert_id="relay-runtime-sigma-match-001",
        scenario_id=real_telemetry["scenario_id"],
        timestamp=FIXED_TIME,
        evidence_refs=[f"event:{real_telemetry_id}"],
        source_event_id=real_telemetry_id,
        rule_id="9eb99343-d336-4020-a3cd-67f3819e68ee",
        rule_version=1,
        rule_title="Synthetic runtime Sigma transport check",
        rule_level="medium",
        rule_status="test",
        rule_sha256="a" * 64,
        rule_tags=["attack.execution"],
        matched_selections=["selection_runtime_smoke"],
        source_name="runtime-smoke.xml",
        source_format="windows_event_xml",
        source_timestamp=FIXED_TIME,
        source_category="authentication",
        source_action="logon_failure",
        source_severity=4,
        source_host_name="runtime-smoke-host",
    )
    sigma_producer = KafkaProducer(
        bootstrap_servers=[KAFKA_BOOTSTRAP],
        **kafka_client_security_options([KAFKA_BOOTSTRAP]),
        acks="all",
        retries=3,
        max_in_flight_requests_per_connection=1,
    )
    try:
        sigma_meta = sigma_producer.send(
            "security.sigma.matches",
            key=sigma_event.event_id.encode("utf-8"),
            value=json.dumps(
                sigma_event.model_dump(mode="json"),
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8"),
        ).get(timeout=15)
    finally:
        sigma_producer.close(timeout=10)

    sigma_rows = _wait_records(
        {sigma_event.event_id: "sigma_rule_match"},
        timeout=45.0,
    )
    if len([row for row in sigma_rows if row[0] == sigma_event.event_id]) != 1:
        raise AssertionError("Sigma evidence did not arrive exactly once in SOC storage")

    sigma_feed = _http_json(SOC_URL + "/api/v1/telemetry/sigma-matches?limit=100")
    sigma_visible = [
        item for item in sigma_feed
        if item.get("details", {}).get("rule_id") == sigma_event.rule_id
        and item.get("details", {}).get("source_event_id") == real_telemetry_id
    ]
    if len(sigma_visible) != 1:
        raise AssertionError("Sigma-derived record is not visible through the authenticated SOC read route")

    # Source-only events above were confirmed to create zero incidents before
    # this derived match. A Sigma-only case must remain manual review.
    correlated_sigma = _http_json(
        SOC_URL + "/api/v1/incidents/correlate",
        {"scenario_id": real_telemetry["scenario_id"]},
    )
    if (
        "sigma_match_ids" not in correlated_sigma
        or sigma_event.event_id not in correlated_sigma["sigma_match_ids"]
        or real_telemetry_id not in correlated_sigma.get("record_ids", [])
    ):
        raise AssertionError(f"Sigma match was not attached to the correlated evidence case: {correlated_sigma!r}")
    if not any(
        "sigma.source_event_id" in edge.get("matched_keys", [])
        for edge in correlated_sigma.get("edges", [])
    ):
        raise AssertionError("Sigma match did not link through its exact source event ID")

    sigma_decision = _http_json(
        SOC_URL + f"/api/v1/incidents/{correlated_sigma['incident_id']}/triage",
        {},
    )
    if sigma_decision.get("final_verdict") != "NEEDS_HUMAN":
        raise AssertionError(f"Sigma-only signal escaped human review: {sigma_decision!r}")

    incidents_after_sigma = _http_json(SOC_URL + "/api/v1/incidents")
    if len(incidents_after_sigma) != 1:
        raise AssertionError("Expected exactly one human-review candidate after the Sigma-only event")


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
        **kafka_client_security_options([KAFKA_BOOTSTRAP]),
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
        **kafka_client_security_options([KAFKA_BOOTSTRAP]),
        group_id="chain2wire-relay-runtime-smoke",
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
                "real_trace_telemetry_record": {
                    "record_id": real_telemetry_id,
                    "source_name": "zeek-doc-tmi1-trace",
                    "source_format": real_details.get("source_format"),
                    "destination_ip": real_details.get("destination_ip"),
                    "replay_inserted": zeek_replay.get("inserted"),
                    "replay_duplicates": zeek_replay.get("duplicates"),
                    "parser_only_not_detection_evidence": True,
                },
                "drift_is_context_only": True,
                "source_only_incidents_before_sigma_match": len(incidents),
                "sigma_match_topic": "security.sigma.matches",
                "sigma_record_id": sigma_event.event_id,
                "sigma_topic_partition": sigma_meta.partition,
                "sigma_topic_offset": sigma_meta.offset,
                "sigma_visible_in_soc_read_api": len(sigma_visible) == 1,
                "sigma_exact_source_event_link_verified": True,
                "sigma_only_triage_verdict": sigma_decision["final_verdict"],
                "sigma_match_transport_fixture_only_not_detection_benchmark": True,
                "duplicate_topic": topic,
                "duplicate_record_id": "relay-runtime-pr-001",
                "duplicate_committed_offset": duplicate_offset,
                "soc_api_outage_recovery": outage_recovery,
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
