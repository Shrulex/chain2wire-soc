from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import replace

import pytest

from services.live.settings import LiveSettings
from services.live.worker import process_envelope, run_worker, validate_envelope
from shared.schemas import SecurityTelemetryEvent


def make_settings() -> LiveSettings:
    return LiveSettings(
        mode="LIVE",
        database_url="postgresql://live:local-only@live-postgres:5432/chain2wire",
        migration_database_url="postgresql://live:local-only@live-postgres:5432/chain2wire",
        kafka_bootstrap_servers="redpanda:9092",
        kafka_topic="chain2wire.live.events.v1",
        kafka_dlq_topic="chain2wire.live.quarantine.v1",
        s3_endpoint_url="http://live-minio:9000",
        s3_region="us-east-1",
        s3_access_key_id="chain2wire-live",
        s3_secret_access_key="local-only-secret-that-is-long-enough",
        raw_bucket="chain2wire-live-raw",
        evidence_bucket="chain2wire-live-evidence",
        ingest_token="i" * 48,
        alert_token="a" * 48,
        read_token="r" * 48,
        telemetry_rpm=120,
        alert_rpm=60,
        worker_stale_seconds=90,
        max_event_bytes=1024 * 1024,
    )


def telemetry_payload(event_id: str = "live:test-event") -> dict:
    return {
        "event_id": event_id,
        "schema_version": "0.1.0",
        "scenario_id": "tenant-scenario-1",
        "timestamp": "2026-12-13T05:00:00+00:00",
        "source_name": "unit-test",
        "source_format": "json",
        "canonical_record_sha256": hashlib.sha256(b"canonical").hexdigest(),
        "category": "process",
        "action": "exec",
    }


def envelope(event_id: str = "live:test-event", *, mode: str = "LIVE", tenant: str = "LIVE") -> dict:
    digest = hashlib.sha256(b"raw sample").hexdigest()
    return {
        "mode": mode,
        "tenant_id": tenant,
        "schema_version": "0.1.0",
        "record_type": "security_telemetry",
        "event_id": event_id,
        "payload": telemetry_payload(event_id),
        "raw_object": {
            "bucket": "chain2wire-live-raw",
            "key": f"LIVE/raw/sha256/{digest[:2]}/{digest}",
            "sha256": digest,
            "size_bytes": len(b"raw sample"),
        },
    }


class FakeObjectStore:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.verified = []

    def check(self):
        return True

    def verify(self, bucket, key, digest, **kwargs):
        self.verified.append((bucket, key, digest, kwargs))
        if self.fail:
            raise RuntimeError("integrity failure")
        return True


class FakeRepository:
    def __init__(self, fail_persist: bool = False):
        self.fail_persist = fail_persist
        self.persisted = []
        self.quarantined = []
        self.heartbeats = []

    def check(self):
        return True

    def persist_message(self, value):
        if self.fail_persist:
            raise RuntimeError("database unavailable")
        self.persisted.append(value)
        return {"duplicate": False, "event_id": value["event_id"], "incidents_created": []}

    def quarantine(self, metadata, *, reason_code):
        self.quarantined.append((metadata, reason_code))

    def heartbeat(self, **kwargs):
        self.heartbeats.append(kwargs)


class FakeFuture:
    def get(self, timeout=None):
        return None


class FakeDLQ:
    def __init__(self):
        self.records = []

    def send(self, topic, *, key, value):
        self.records.append((topic, key, value))
        return FakeFuture()

    def flush(self, timeout=None):
        return None

    def close(self, timeout=None):
        return None


class FakeMessage:
    topic = "chain2wire.live.events.v1"
    partition = 0
    offset = 7

    def __init__(self, value: bytes):
        self.value = value


def test_live_settings_are_role_scoped_and_strict(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    settings = make_settings()
    settings.validate(role="api")
    settings.validate(role="worker")
    settings.validate(role="migrate")

    with pytest.raises(RuntimeError, match="credentials must each contain"):
        replace(settings, read_token="short").validate(role="api")
    with pytest.raises(RuntimeError, match="must be distinct"):
        replace(settings, read_token=settings.ingest_token).validate(role="api")
    with pytest.raises(RuntimeError, match="separate buckets"):
        replace(settings, evidence_bucket=settings.raw_bucket).validate(role="worker")
    with pytest.raises(RuntimeError, match="isolated chain2wire.live"):
        replace(settings, kafka_topic="security.telemetry").validate(role="worker")
    with pytest.raises(RuntimeError, match="unless CHAIN2WIRE_MODE=LIVE"):
        replace(settings, mode="DEMO").validate(role="migrate")
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        replace(settings, database_url="sqlite:///demo.db").validate(role="worker")
    with pytest.raises(RuntimeError, match="HTTPS outside"):
        replace(settings, s3_endpoint_url="http://objects.example.com").validate(role="worker")


def test_migration_role_does_not_require_runtime_secrets():
    settings = LiveSettings.from_env({
        "CHAIN2WIRE_MODE": "LIVE",
        "LIVE_MIGRATION_DATABASE_URL": "postgresql://migrator:secret@db.example:5432/live?sslmode=verify-full&sslrootcert=%2Fetc%2Fssl%2Fca.pem",
    })
    settings.validate(role="migrate")
    with pytest.raises(RuntimeError, match="LIVE_MIGRATION_DATABASE_URL"):
        LiveSettings.from_env({"CHAIN2WIRE_MODE": "LIVE"}).validate(role="migrate")


def test_live_settings_reject_invalid_numeric_environment():
    with pytest.raises(ValueError, match="LIVE_MAX_UPLOAD_BYTES"):
        LiveSettings.from_env({
            "CHAIN2WIRE_MODE": "LIVE",
            "LIVE_MAX_UPLOAD_BYTES": "0",
        })


def test_valid_envelope_is_tenant_pinned_and_schema_validated(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    repo, objects, dlq = FakeRepository(), FakeObjectStore(), FakeDLQ()
    msg = FakeMessage(json.dumps(envelope()).encode())

    result = process_envelope(
        msg.value, msg, settings=make_settings(), repository=repo,
        object_store=objects, dlq_producer=dlq,
    )

    assert result["quarantined"] is False
    assert result["event_id"] == "live:test-event"
    assert len(repo.persisted) == 1
    assert objects.verified[0][3]["expected_size"] == len(b"raw sample")
    assert dlq.records == []
    assert isinstance(SecurityTelemetryEvent.model_validate(repo.persisted[0]["payload"]), SecurityTelemetryEvent)


def test_wrong_tenant_is_quarantined_without_payload_leak(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    bad = envelope(mode="DEMO", tenant="DEMO")
    bad["payload"]["message"] = "sensitive-user-data"
    msg = FakeMessage(json.dumps(bad).encode())
    repo, dlq = FakeRepository(), FakeDLQ()

    result = process_envelope(
        msg.value, msg, settings=make_settings(), repository=repo,
        object_store=FakeObjectStore(), dlq_producer=dlq,
    )

    assert result["quarantined"] is True
    assert result["reason_code"] == "cross_tenant_or_mode_message"
    assert len(repo.quarantined) == 1
    dlq_json = json.dumps(dlq.records[0][2])
    assert "sensitive-user-data" not in dlq_json
    assert "payload" not in dlq.records[0][2]


def test_invalid_json_is_quarantined_with_digest_only():
    raw = b'{"authorization":"secret-do-not-copy"'
    msg = FakeMessage(raw)
    repo, dlq = FakeRepository(), FakeDLQ()

    result = process_envelope(
        raw, msg, settings=make_settings(), repository=repo,
        object_store=FakeObjectStore(), dlq_producer=dlq,
    )

    assert result["reason_code"] == "message_json_invalid"
    assert repo.quarantined[0][0]["payload_sha256"] == hashlib.sha256(raw).hexdigest()
    assert "secret-do-not-copy" not in json.dumps(dlq.records[0][2])


def test_content_conflict_is_quarantined_instead_of_poison_retry():
    repo, dlq = FakeRepository(), FakeDLQ()

    class ConflictRepository(FakeRepository):
        def persist_message(self, _value):
            from services.live.postgres import LiveRecordConflict
            raise LiveRecordConflict("event id conflict")

    repo = ConflictRepository()
    msg = FakeMessage(json.dumps(envelope()).encode())
    result = process_envelope(
        msg.value, msg, settings=make_settings(), repository=repo,
        object_store=FakeObjectStore(), dlq_producer=dlq,
    )
    assert result == {"quarantined": True, "reason_code": "event_id_payload_conflict"}
    assert repo.quarantined


class FakeConsumer:
    def __init__(self, msg, stop_event, fail_commit=False):
        self.msg = msg
        self.stop_event = stop_event
        self.commits = []
        self.seeks = []
        self.fail_commit = fail_commit
        self.closed = False

    def poll(self, **_kwargs):
        if self.msg is None:
            return {}
        item, self.msg = self.msg, None
        return {0: [item]}

    def commit(self, offsets=None):
        self.commits.append(offsets)
        if self.fail_commit:
            raise RuntimeError("broker commit unavailable")
        self.stop_event.set()

    def seek(self, topic_partition, offset):
        self.seeks.append((topic_partition, offset))
        self.stop_event.set()

    def close(self, **_kwargs):
        self.closed = True


def test_worker_commits_only_after_database_persistence(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    msg = FakeMessage(json.dumps(envelope()).encode())
    consumer = FakeConsumer(msg, stop)
    repo, objects, dlq = FakeRepository(), FakeObjectStore(), FakeDLQ()
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    run_worker(
        settings=make_settings(), repository=repo, object_store=objects,
        consumer=consumer, dlq_producer=dlq, stop_event=stop, sleep=lambda _seconds: None,
    )

    assert len(repo.persisted) == 1
    assert consumer.commits == [None]
    assert consumer.seeks == []
    assert consumer.closed


def test_worker_does_not_commit_when_postgres_persistence_fails(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    msg = FakeMessage(json.dumps(envelope()).encode())
    consumer = FakeConsumer(msg, stop)
    repo = FakeRepository(fail_persist=True)
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    run_worker(
        settings=make_settings(), repository=repo, object_store=FakeObjectStore(),
        consumer=consumer, dlq_producer=FakeDLQ(), stop_event=stop, sleep=lambda _seconds: None,
    )

    assert consumer.commits == []
    assert len(consumer.seeks) == 1
    topic_partition, offset = consumer.seeks[0]
    assert topic_partition.topic == msg.topic
    assert topic_partition.partition == msg.partition
    assert offset == msg.offset
    assert consumer.closed



def test_worker_seeks_original_partition_when_commit_acknowledgement_fails(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    msg = FakeMessage(json.dumps(envelope()).encode())
    consumer = FakeConsumer(msg, stop, fail_commit=True)
    repo, objects, dlq = FakeRepository(), FakeObjectStore(), FakeDLQ()
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    run_worker(
        settings=make_settings(), repository=repo, object_store=objects,
        consumer=consumer, dlq_producer=dlq, stop_event=stop, sleep=lambda _seconds: None,
    )

    # The database write may have succeeded before the broker acknowledgement
    # failed. Re-seek the exact source partition/offset so idempotent persistence
    # protects the next delivery.
    assert len(repo.persisted) == 1
    assert consumer.commits == [None]
    assert len(consumer.seeks) == 1
    topic_partition, offset = consumer.seeks[0]
    assert topic_partition.topic == msg.topic
    assert topic_partition.partition == msg.partition
    assert offset == msg.offset


def test_worker_replays_after_ambiguous_commit_ack_without_duplicate_persistence(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    msg = FakeMessage(json.dumps(envelope()).encode())

    class IdempotentRepository(FakeRepository):
        def __init__(self):
            super().__init__()
            self.records_by_id = {}
            self.persist_calls = 0
            self.duplicate_calls = 0

        def persist_message(self, value):
            self.persist_calls += 1
            event_id = value["event_id"]
            existing = self.records_by_id.get(event_id)
            if existing is not None:
                # Mirror the LIVE uniqueness contract: an exact replay is a
                # duplicate; reuse of the same id for different content is a conflict.
                if (
                    existing["record_type"] != value["record_type"]
                    or existing["raw_object"]["sha256"] != value["raw_object"]["sha256"]
                ):
                    raise RuntimeError("LIVE event_id already exists with different content")
                self.duplicate_calls += 1
                return {
                    "duplicate": True,
                    "event_id": event_id,
                    "incidents_created": [],
                }
            self.records_by_id[event_id] = value
            self.persisted.append(value)
            return {
                "duplicate": False,
                "event_id": event_id,
                "incidents_created": [],
            }

    class AmbiguousCommitConsumer:
        def __init__(self):
            self.pending = [msg]
            self.poll_calls = 0
            self.commit_calls = 0
            self.seeks = []
            self.closed = False

        def poll(self, **_kwargs):
            self.poll_calls += 1
            if not self.pending:
                return {}
            item = self.pending.pop(0)
            return {0: [item]}

        def commit(self, offsets=None):
            self.commit_calls += 1
            if self.commit_calls == 1:
                # The broker may have applied the commit even though the
                # consumer did not receive its acknowledgement.
                raise TimeoutError("broker commit acknowledgement timed out")
            stop.set()

        def seek(self, topic_partition, offset):
            self.seeks.append((topic_partition, offset))
            # Simulate redelivery of the same record after the rewind.
            self.pending.insert(0, msg)

        def close(self, **_kwargs):
            self.closed = True

    consumer = AmbiguousCommitConsumer()
    repo, objects, dlq = IdempotentRepository(), FakeObjectStore(), FakeDLQ()
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    run_worker(
        settings=make_settings(),
        repository=repo,
        object_store=objects,
        consumer=consumer,
        dlq_producer=dlq,
        stop_event=stop,
        sleep=lambda _seconds: None,
    )

    assert consumer.poll_calls == 2
    assert consumer.commit_calls == 2
    assert len(consumer.seeks) == 1
    topic_partition, offset = consumer.seeks[0]
    assert topic_partition.topic == msg.topic
    assert topic_partition.partition == msg.partition
    assert offset == msg.offset
    assert repo.persist_calls == 2
    assert repo.duplicate_calls == 1
    assert len(repo.persisted) == 1
    assert len(repo.records_by_id) == 1
    assert any(item.get("error_class") == "TimeoutError" for item in repo.heartbeats)
    assert dlq.records == []
    assert consumer.closed


def test_worker_does_not_commit_when_object_store_network_request_fails(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    msg = FakeMessage(json.dumps(envelope()).encode())
    consumer = FakeConsumer(msg, stop)

    class UnavailableObjectStore(FakeObjectStore):
        def verify(self, *_args, **_kwargs):
            raise ConnectionError("object-store endpoint unavailable")

    repo, objects, dlq = FakeRepository(), UnavailableObjectStore(), FakeDLQ()
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    run_worker(
        settings=make_settings(), repository=repo, object_store=objects,
        consumer=consumer, dlq_producer=dlq, stop_event=stop, sleep=lambda _seconds: None,
    )

    assert repo.persisted == []
    assert repo.quarantined == []
    assert dlq.records == []
    assert consumer.commits == []
    assert len(consumer.seeks) == 1
    topic_partition, offset = consumer.seeks[0]
    assert topic_partition.topic == msg.topic
    assert topic_partition.partition == msg.partition
    assert offset == msg.offset
    assert consumer.closed


def test_worker_stops_if_failed_offset_cannot_be_rewound(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    stop = threading.Event()
    first = FakeMessage(json.dumps(envelope("live:first-event")).encode())
    second = FakeMessage(json.dumps(envelope("live:second-event")).encode())
    second.offset = 8

    class FlakyObjectStore(FakeObjectStore):
        def __init__(self):
            super().__init__()
            self.verify_calls = 0

        def verify(self, *_args, **_kwargs):
            self.verify_calls += 1
            if self.verify_calls == 1:
                raise ConnectionError("temporary object-store failure")
            return True

    class UnseekableTwoMessageConsumer:
        def __init__(self):
            self.messages = [first, second]
            self.poll_calls = 0
            self.commits = []
            self.seeks = []
            self.closed = False

        def poll(self, **_kwargs):
            self.poll_calls += 1
            if not self.messages:
                return {}
            return {0: [self.messages.pop(0)]}

        def commit(self, offsets=None):
            self.commits.append(offsets)
            stop.set()

        def seek(self, topic_partition, offset):
            self.seeks.append((topic_partition, offset))
            raise RuntimeError("partition assignment was lost")

        def close(self, **_kwargs):
            self.closed = True

    consumer = UnseekableTwoMessageConsumer()
    repo, objects, dlq = FakeRepository(), FlakyObjectStore(), FakeDLQ()
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    with pytest.raises(RuntimeError, match="cannot safely rewind"):
        run_worker(
            settings=make_settings(), repository=repo, object_store=objects,
            consumer=consumer, dlq_producer=dlq, stop_event=stop, sleep=lambda _seconds: None,
        )

    assert stop.is_set()
    assert consumer.poll_calls == 1
    assert consumer.commits == []
    assert len(consumer.seeks) == 1
    assert repo.persisted == []
    assert dlq.records == []
    assert objects.verify_calls == 1
    assert consumer.closed


def test_worker_closes_owned_object_store_when_consumer_construction_fails(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    owned_objects = FakeObjectStore()
    owned_objects.closed = False
    owned_objects.close = lambda: setattr(owned_objects, "closed", True)

    def fail_consumer(_settings):
        raise RuntimeError("consumer construction failed")

    monkeypatch.setattr("services.live.worker.S3ObjectStore", lambda _settings: owned_objects)
    monkeypatch.setattr("services.live.worker.create_consumer", fail_consumer)
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    with pytest.raises(RuntimeError, match="consumer construction failed"):
        run_worker(
            settings=make_settings(),
            repository=FakeRepository(),
            stop_event=threading.Event(),
        )

    assert owned_objects.closed is True


def test_worker_closes_partial_resources_when_dlq_construction_fails(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    owned_objects = FakeObjectStore()
    owned_objects.closed = False
    owned_objects.close = lambda: setattr(owned_objects, "closed", True)
    stop = threading.Event()
    consumer = FakeConsumer(None, stop)

    def fail_dlq(_settings):
        raise RuntimeError("quarantine producer construction failed")

    monkeypatch.setattr("services.live.worker.S3ObjectStore", lambda _settings: owned_objects)
    monkeypatch.setattr("services.live.worker.create_consumer", lambda _settings: consumer)
    monkeypatch.setattr("services.live.worker.create_dlq_producer", fail_dlq)
    monkeypatch.setattr("services.live.worker.signal.signal", lambda *_args: None)

    with pytest.raises(RuntimeError, match="quarantine producer construction failed"):
        run_worker(
            settings=make_settings(),
            repository=FakeRepository(),
            stop_event=stop,
        )

    assert consumer.closed is True
    assert owned_objects.closed is True


def test_live_worker_accepts_typed_zeek_context_from_raw_bucket():
    raw = b'{"zeek_uid":"C417"}'
    digest = hashlib.sha256(raw).hexdigest()
    payload = {
        "event_id": "live:zeek-file:00000",
        "schema_version": "0.1.0",
        "scenario_id": "investigation-417",
        "timestamp": "2026-12-20T10:00:00+00:00",
        "evidence_refs": ["zeek:conn:C417", "sha256:" + digest],
        "zeek_uid": "C417",
        "src_ip": "192.0.2.10",
        "src_port": 53000,
        "dst_ip": "198.51.100.20",
        "dst_port": 443,
        "transport_protocol": "tcp",
        "application_protocol": "unknown",
    }
    message = {
        "mode": "LIVE",
        "tenant_id": "LIVE",
        "schema_version": "0.1.0",
        "record_type": "zeek_connection",
        "event_id": payload["event_id"],
        "payload": payload,
        "raw_object": {
            "bucket": make_settings().raw_bucket,
            "key": "LIVE/raw/sha256/" + digest[:2] + "/" + digest,
            "sha256": digest,
            "size_bytes": len(raw),
        },
    }

    validated = validate_envelope(
        message, settings=make_settings(), object_store=FakeObjectStore()
    )

    assert validated["record_type"] == "zeek_connection"
    assert validated["payload"]["zeek_uid"] == "C417"
    assert validated["payload"]["scenario_id"] == "investigation-417"



def test_live_worker_accepts_typed_distribution_drift_context(monkeypatch):
    monkeypatch.setenv("KAFKA_SECURITY_PROTOCOL", "SSL")
    digest = hashlib.sha256(b"drift evidence").hexdigest()
    drift = {
        "event_id": "drift-live-1",
        "event_type": "flow_drift_observation",
        "scenario_id": "tenant-scenario-1",
        "timestamp": "2026-12-13T05:00:00+00:00",
        "window_id": "window-1",
        "sample_count": 120,
        "feature_names": ["mean_packet_bytes", "p95_iat_ms"],
        "drift_features": ["mean_packet_bytes"],
        "feature_p_values": {"mean_packet_bytes": 0.001, "p95_iat_ms": 0.5},
        "family_alpha": 0.01,
        "per_feature_alpha": 0.005,
        "payload_bytes_used": False,
        "attack_labels_present": False,
        "online_model_adaptation": False,
    }
    value = {
        "mode": "LIVE", "tenant_id": "LIVE", "schema_version": "0.1.0",
        "record_type": "flow_drift_observation", "event_id": drift["event_id"],
        "payload": drift,
        "raw_object": {
            "bucket": "chain2wire-live-evidence",
            "key": f"LIVE/evidence/sha256/{digest[:2]}/{digest}",
            "sha256": digest, "size_bytes": len(b"drift evidence"),
        },
    }
    result = validate_envelope(value, settings=make_settings(), object_store=FakeObjectStore())
    assert result["record_type"] == "flow_drift_observation"
    assert result["payload"]["online_model_adaptation"] is False
