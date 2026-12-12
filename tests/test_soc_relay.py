from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from services.soc.relay import (
    InvalidRelayMessage,
    NonRetryableDeliveryError,
    RetryableDeliveryError,
    build_record_request,
    post_record_to_soc,
    relay_message,
)
from shared.schemas import (
    BuildScenarioEvent,
    FlowDriftObservation,
    PullRequestEvent,
    SigmaRuleMatchEvent,
    ZeekConnectionEvent,
)


def _message(topic: str, payload: dict, *, partition: int = 0, offset: int = 7):
    return SimpleNamespace(
        topic=topic,
        partition=partition,
        offset=offset,
        value=json.dumps(payload).encode("utf-8"),
    )


def _valid_events():
    return [
        (
            "pr.events",
            PullRequestEvent(
                event_id="relay-pr-001",
                scenario_id="relay-scenario-001",
                pr_id="owner/repo#pr-1",
                repository="owner/repo",
                pr_number=1,
                action="opened",
                head_sha="a" * 40,
                base_sha="b" * 40,
            ).model_dump(mode="json"),
            "pull_request",
        ),
        (
            "build.events",
            BuildScenarioEvent(
                event_id="relay-build-001",
                scenario_id="relay-scenario-001",
                repository="owner/repo",
                commit_sha="a" * 40,
                build_id="build-001",
                container_id="container-001",
                package_manager="npm",
                scenario_kind="suspicious_hook",
            ).model_dump(mode="json"),
            "build_scenario",
        ),
        (
            "zeek.flows",
            ZeekConnectionEvent(
                event_id="relay-zeek-001",
                scenario_id="relay-scenario-001",
                zeek_uid="C2WRELAY001",
                src_ip="192.0.2.10",
                src_port=53000,
                dst_ip="198.51.100.20",
                dst_port=443,
                transport_protocol="tcp",
                application_protocol="unknown",
            ).model_dump(mode="json"),
            "zeek_connection",
        ),
        (
            "wire.drift",
            FlowDriftObservation(
                event_id="relay-drift-001",
                scenario_id="relay-scenario-001",
                window_id="window-001",
                sample_count=100,
                feature_names=["mean_packet_bytes", "p95_iat_ms"],
                drift_features=["mean_packet_bytes"],
                feature_p_values={
                    "mean_packet_bytes": 0.001,
                    "p95_iat_ms": 0.5,
                },
                family_alpha=0.01,
                per_feature_alpha=0.005,
            ).model_dump(mode="json"),
            "flow_drift_observation",
        ),
        (
            "security.sigma.matches",
            SigmaRuleMatchEvent(
                event_id="sigma-relay-001",
                alert_id="sigma-relay-001",
                source_event_id="relay-telemetry-001",
                scenario_id="relay-scenario-001",
                rule_id="9eb99343-d336-4020-a3cd-67f3819e68ee",
                rule_version=2,
                rule_title="Account Tampering",
                rule_level="medium",
                rule_status="test",
                rule_sha256="a" * 64,
                rule_tags=["attack.initial-access"],
                matched_selections=["selection_eid", "selection_status"],
                source_name="security.xml",
                source_format="windows_event_xml",
                source_category="authentication",
            ).model_dump(mode="json"),
            "sigma_rule_match",
        ),
    ]


@pytest.mark.parametrize("topic,payload,expected_type", _valid_events())
def test_build_record_request_validates_all_source_topics(topic, payload, expected_type):
    request = build_record_request(topic, json.dumps(payload).encode("utf-8"))

    assert request["record_type"] == expected_type
    assert request["payload"]["event_id"] == payload["event_id"]
    assert request["payload"]["scenario_id"] == payload["scenario_id"]


def test_build_record_request_rejects_topic_schema_mismatch():
    payload = _valid_events()[0][1]

    with pytest.raises(InvalidRelayMessage, match="schema validation"):
        build_record_request("build.events", json.dumps(payload).encode("utf-8"))


def test_build_record_request_rejects_unknown_topic_invalid_json_and_oversize():
    payload = json.dumps(_valid_events()[0][1]).encode("utf-8")

    with pytest.raises(InvalidRelayMessage, match="unsupported source topic"):
        build_record_request("unknown.topic", payload)
    with pytest.raises(InvalidRelayMessage, match="valid JSON"):
        build_record_request("pr.events", b"{broken")
    with pytest.raises(InvalidRelayMessage, match="1 MiB"):
        build_record_request("pr.events", b"x" * (1024 * 1024 + 1))


def test_valid_message_is_committed_only_after_soc_delivery():
    topic, payload, _ = _valid_events()[0]
    message = _message(topic, payload)
    calls = []
    delivered = []
    quarantined = []

    result = relay_message(
        message,
        deliver=lambda request: (delivered.append(request), calls.append("delivered")),
        quarantine=lambda envelope: (quarantined.append(envelope), calls.append("quarantined")),
        commit=lambda: calls.append("committed"),
    )

    assert result == "delivered"
    assert calls == ["delivered", "committed"]
    assert len(delivered) == 1
    assert delivered[0]["record_type"] == "pull_request"
    assert quarantined == []


def test_invalid_message_is_quarantined_without_copying_untrusted_payload():
    message = _message(
        "pr.events",
        {"event_id": "bad-event-1", "password": "must-not-leak"},
        partition=2,
        offset=19,
    )
    calls = []
    quarantined = []

    result = relay_message(
        message,
        deliver=lambda request: pytest.fail("invalid payload must not reach SOC"),
        quarantine=lambda envelope: (quarantined.append(envelope), calls.append("quarantined")),
        commit=lambda: calls.append("committed"),
    )

    assert result == "quarantined"
    assert calls == ["quarantined", "committed"]
    envelope = quarantined[0]
    assert envelope["source_topic"] == "pr.events"
    assert envelope["source_partition"] == 2
    assert envelope["source_offset"] == 19
    assert envelope["event_id"] == "bad-event-1"
    assert len(envelope["payload_sha256"]) == 64
    assert "password" not in json.dumps(envelope)
    assert "must-not-leak" not in json.dumps(envelope)


def test_permanent_soc_rejection_is_quarantined_and_acknowledged():
    message = _message("pr.events", _valid_events()[0][1])
    calls = []

    result = relay_message(
        message,
        deliver=lambda request: (_ for _ in ()).throw(NonRetryableDeliveryError(422)),
        quarantine=lambda envelope: calls.append(("quarantine", envelope["failure_reason"])),
        commit=lambda: calls.append(("commit", None)),
    )

    assert result == "quarantined"
    assert calls[0][0] == "quarantine"
    assert calls[1] == ("commit", None)


def test_transient_soc_failure_does_not_commit_or_quarantine():
    message = _message("pr.events", _valid_events()[0][1])
    calls = []

    with pytest.raises(RetryableDeliveryError):
        relay_message(
            message,
            deliver=lambda request: (_ for _ in ()).throw(
                RetryableDeliveryError("SOC temporarily unavailable")
            ),
            quarantine=lambda envelope: calls.append("quarantined"),
            commit=lambda: calls.append("committed"),
        )

    assert calls == []


def test_quarantine_failure_does_not_commit_source_offset():
    message = _message("invalid.topic", {"event_id": "bad-event"})
    calls = []

    with pytest.raises(RuntimeError, match="DLQ unavailable"):
        relay_message(
            message,
            deliver=lambda request: pytest.fail("unexpected delivery"),
            quarantine=lambda envelope: (_ for _ in ()).throw(
                RuntimeError("DLQ unavailable")
            ),
            commit=lambda: calls.append("committed"),
        )

    assert calls == []


def test_soc_base_url_rejects_credentials_query_and_non_http_schemes():
    payload = {"record_type": "pull_request", "payload": _valid_events()[0][1]}

    with pytest.raises(ValueError, match="base URL"):
        post_record_to_soc(payload, base_url="file:///tmp/soc")
    with pytest.raises(ValueError, match="base URL"):
        post_record_to_soc(payload, base_url="https://user:pass@example.invalid")
    with pytest.raises(ValueError, match="base URL"):
        post_record_to_soc(payload, base_url="https://example.invalid?token=x")


def test_post_record_to_soc_sends_only_typed_record_input(monkeypatch):
    import services.soc.relay as relay_module

    payload = {"record_type": "pull_request", "payload": _valid_events()[0][1]}
    observed = {}

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    def fake_urlopen(request, timeout):
        observed["url"] = request.full_url
        observed["method"] = request.get_method()
        observed["body"] = json.loads(request.data)
        observed["timeout"] = timeout
        observed["authorization"] = request.get_header("Authorization")
        return Response()

    monkeypatch.setattr(relay_module, "urlopen", fake_urlopen)
    post_record_to_soc(
        payload,
        base_url="http://soc-api:8002",
        timeout_seconds=2.5,
        api_token="relay-test-secret",
        allow_insecure_http=True,
    )

    assert observed["authorization"] == "Bearer relay-test-secret"
    assert observed["url"] == "http://soc-api:8002/api/v1/records"
    assert observed["method"] == "POST"
    assert observed["body"] == payload
    assert observed["timeout"] == 2.5


def test_post_record_to_soc_classifies_permanent_and_retryable_http_errors(monkeypatch):
    from urllib.error import HTTPError

    import services.soc.relay as relay_module

    payload = {"record_type": "pull_request", "payload": _valid_events()[0][1]}

    def permanent_error(request, timeout):
        raise HTTPError(request.full_url, 422, "invalid record", {}, None)

    monkeypatch.setattr(relay_module, "urlopen", permanent_error)
    with pytest.raises(NonRetryableDeliveryError) as permanent:
        post_record_to_soc(payload, base_url="http://soc-api:8002")
    assert permanent.value.status_code == 422

    def retryable_error(request, timeout):
        raise HTTPError(request.full_url, 503, "service unavailable", {}, None)

    monkeypatch.setattr(relay_module, "urlopen", retryable_error)
    with pytest.raises(RetryableDeliveryError, match="HTTP 503"):
        post_record_to_soc(payload, base_url="http://soc-api:8002")


def test_relay_to_soc_api_is_idempotent_on_at_least_once_replay():
    from fastapi.testclient import TestClient

    from services.soc.main import create_app
    from services.soc.store import SQLiteSocStore

    store = SQLiteSocStore()
    app = create_app(store=store)
    topic, payload, _ = _valid_events()[0]
    message = _message(topic, payload)
    commits = []
    responses = []

    with TestClient(app) as client:
        def deliver(record_input):
            response = client.post("/api/v1/records", json=record_input)
            if response.status_code == 409:
                raise NonRetryableDeliveryError(409)
            if 400 <= response.status_code < 500:
                raise NonRetryableDeliveryError(response.status_code)
            if not 200 <= response.status_code < 300:
                raise RetryableDeliveryError(
                    f"SOC API returned HTTP {response.status_code}"
                )
            responses.append(response.json())

        for _ in range(2):
            assert relay_message(
                message,
                deliver=deliver,
                quarantine=lambda envelope: pytest.fail("valid replay must not be quarantined"),
                commit=lambda: commits.append("committed"),
            ) == "delivered"

    stored = store.records_for_scenario("relay-scenario-001")
    assert len(stored) == 1
    assert stored[0].event_id == "relay-pr-001"
    assert responses[0]["duplicate"] is False
    assert responses[1]["duplicate"] is True
    assert commits == ["committed", "committed"]


def test_relayed_drift_context_alone_cannot_create_an_incident():
    from fastapi.testclient import TestClient

    from services.soc.main import create_app
    from services.soc.store import SQLiteSocStore

    store = SQLiteSocStore()
    app = create_app(store=store)
    topic, payload, _ = _valid_events()[3]
    message = _message(topic, payload)

    with TestClient(app) as client:
        result = relay_message(
            message,
            deliver=lambda record_input: _assert_soc_record_accepted(client, record_input),
            quarantine=lambda envelope: pytest.fail("valid drift context must not be quarantined"),
            commit=lambda: None,
        )
        correlation = client.post(
            "/api/v1/incidents/correlate",
            json={"scenario_id": "relay-scenario-001"},
        )

    assert result == "delivered"
    assert correlation.status_code == 422
    assert "at least one code or encrypted-flow alert" in correlation.json()["detail"]


def _assert_soc_record_accepted(client, record_input):
    response = client.post("/api/v1/records", json=record_input)
    assert response.status_code == 200


def test_commit_source_offset_does_not_advance_other_partitions():
    from kafka.structs import OffsetAndMetadata

    from services.soc.relay import _commit_source_offset

    topic_partition = object()

    class Consumer:
        committed = None

        def commit(self, offsets):
            self.committed = offsets

    consumer = Consumer()
    _commit_source_offset(consumer, topic_partition, 7)

    assert list(consumer.committed) == [topic_partition]
    committed_offset = consumer.committed[topic_partition]
    assert isinstance(committed_offset, OffsetAndMetadata)
    assert committed_offset.offset == 8
    if hasattr(committed_offset, "leader_epoch"):
        assert committed_offset.leader_epoch == -1


def test_relay_refuses_to_send_soc_bearer_token_over_http_without_explicit_local_override(monkeypatch):
    payload = {"record_type": "pull_request", "payload": _valid_events()[0][1]}
    with pytest.raises(ValueError, match="requires HTTPS"):
        post_record_to_soc(
            payload,
            base_url="http://soc-api:8002",
            api_token="must-not-travel-in-cleartext",
        )


def test_relay_retry_log_includes_safe_source_offset_metadata(monkeypatch, caplog):
    import logging

    import services.soc.relay as relay_module

    message = _message(
        "pr.events",
        _valid_events()[0][1],
        partition=3,
        offset=29,
    )

    class StopAfterRetry:
        stopped = False

        def is_set(self):
            return self.stopped

        def wait(self, timeout):
            self.stopped = True

    class Consumer:
        def __init__(self):
            self.delivered = False
            self.seek_calls = []
            self.commit_calls = []

        def poll(self, timeout_ms, max_records):
            assert timeout_ms == 1000
            assert max_records == 1
            if self.delivered:
                return {}
            self.delivered = True
            from kafka.structs import TopicPartition

            partition = TopicPartition("pr.events", 3)
            return {partition: [message]}

        def seek(self, topic_partition, offset):
            self.seek_calls.append((topic_partition.topic, topic_partition.partition, offset))

        def commit(self, offsets):
            self.commit_calls.append(offsets)

    class Producer:
        pass

    monkeypatch.setattr(
        relay_module,
        "post_record_to_soc",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RetryableDeliveryError("SOC temporarily unavailable")
        ),
    )
    consumer = Consumer()
    stop = StopAfterRetry()

    with caplog.at_level(logging.WARNING, logger="chain2wire.soc.relay"):
        relay_module.run_relay(
            consumer,
            Producer(),
            soc_api_url="http://soc-api:8002",
            retry_delay_seconds=0,
            stop_event=stop,
        )

    assert consumer.seek_calls == [("pr.events", 3, 29)]
    assert consumer.commit_calls == []
    assert "topic=pr.events partition=3 offset=29" in caplog.text
    assert "RetryableDeliveryError" in caplog.text
    assert "SOC temporarily unavailable" not in caplog.text
