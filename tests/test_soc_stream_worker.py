from __future__ import annotations

import hashlib
import json
import threading

import pytest

from services.soc.runtime import SocModeSettings
from services.soc.stream_worker import process_soc_message, run_stream_worker


def _settings(mode: str) -> SocModeSettings:
    prefix = "demo" if mode == "demo" else "live"
    tenant = mode.upper()
    return SocModeSettings(
        mode=mode,
        tenant_id=tenant,
        database_url=f"postgresql://{prefix}_app:secret@{prefix}-postgres:5432/soc",
        database_schema=prefix,
        kafka_bootstrap_servers="redpanda:9092",
        kafka_topic=f"chain2wire.{prefix}.events.v1",
        kafka_dlq_topic=f"chain2wire.{prefix}.quarantine.v1",
        s3_endpoint_url=f"http://{prefix}-minio:9000",
        s3_region="us-east-1",
        s3_access_key_id=f"{prefix}-app",
        s3_secret_access_key="s" * 48,
        raw_bucket=f"chain2wire-{prefix}-raw",
        evidence_bucket=f"chain2wire-{prefix}-evidence",
        max_event_bytes=1024 * 1024,
        ingest_token="i" * 48,
        read_token="r" * 48,
        demo_operator_token="o" * 48 if mode == "demo" else "",
        demo_reset_token="x" * 48 if mode == "demo" else "",
    )


class Message:
    topic = "chain2wire.live.events.v1"
    partition = 0
    offset = 12


class Store:
    def __init__(self, *, epoch=1, existing_run=None):
        self.epoch = epoch
        self.existing_run = existing_run
        self.audit_entries = []
        self.demo_events = []
        self.run_updates = []
        self.completion_checks = []

    def check(self):
        return True

    def get_demo_epoch(self):
        return self.epoch

    def audit(self, action, details, *, actor="system"):
        self.audit_entries.append((action, details, actor))

    def get_demo_run(self, run_id):
        return self.existing_run

    def update_demo_run(self, run_id, *, status, result=None):
        self.run_updates.append((run_id, status, result))

    def record_demo_event(self, run_id, *, stage, status, payload=None):
        self.demo_events.append((run_id, stage, status, payload))

    def complete_demo_run_if_ready(self, run_id, *, expected_records, result=None):
        self.completion_checks.append((run_id, expected_records, result))
        return False


class Objects:
    def __init__(self):
        self.verified = []

    def check(self):
        return True

    def verify(self, bucket, key, sha256, **kwargs):
        self.verified.append((bucket, key, sha256, kwargs))
        return True


class Future:
    def get(self, timeout=None):
        return None


class DLQ:
    def __init__(self):
        self.messages = []

    def send(self, topic, *, key, value):
        self.messages.append((topic, key, value))
        return Future()


class Engine:
    def __init__(self, failure=None):
        self.failure = failure
        self.calls = []

    def ingest(self, record_type, payload):
        if self.failure:
            raise self.failure
        self.calls.append((record_type, payload))
        return {
            "record_id": payload["event_id"],
            "record_type": record_type,
            "scenario_id": payload.get("scenario_id", "scenario"),
            "duplicate": False,
            "incident": None,
            "decision": None,
            "graph": None,
        }


def _envelope(mode: str, *, run_id: str | None = None, epoch: int = 1):
    tenant = mode.upper()
    prefix = mode
    raw_bytes = b"stored forensic object"
    digest = hashlib.sha256(raw_bytes).hexdigest()
    envelope = {
        "mode": mode,
        "tenant_id": tenant,
        "record_type": "security_telemetry",
        "event_id": "event-1",
        "payload": {
            "event_id": "event-1",
            "scenario_id": "scenario-1",
            "schema_version": "0.1.0",
            "source_name": "unit-test",
        },
        "raw_object": {
            "bucket": f"chain2wire-{prefix}-raw",
            "key": f"{tenant}/raw/sha256/{digest[:2]}/{digest}",
            "sha256": digest,
            "size_bytes": len(raw_bytes),
        },
    }
    if mode == "demo":
        envelope.update({
            "run_id": run_id or "123e4567-e89b-12d3-a456-426614174000",
            "demo_epoch": epoch,
            "sequence": 0,
            "total_records": 1,
            "scenario_id": "scenario-1",
            "attack_tags": [],
        })
    return envelope


def test_demo_stale_epoch_is_discarded_before_evidence_lookup_after_reset():
    settings = _settings("demo")
    store = Store(epoch=3)
    objects, dlq, engine = Objects(), DLQ(), Engine()
    message = Message()
    message.topic = settings.kafka_topic
    envelope = _envelope("demo", epoch=2)
    raw = json.dumps(envelope).encode()

    result = process_soc_message(
        raw, message, settings=settings, store=store, engine=engine,
        object_store=objects, dlq=dlq,
    )

    assert result == {"stale": True}
    assert objects.verified == []
    assert engine.calls == []
    assert dlq.messages == []
    assert store.audit_entries[0][0] == "demo.stale_message_discarded"


def test_live_demo_message_is_quarantined_without_persisting_original_payload():
    settings = _settings("live")
    store, objects, dlq, engine = Store(), Objects(), DLQ(), Engine()
    message = Message()
    envelope = _envelope("demo")
    envelope["payload"]["authorization"] = "Bearer sensitive"
    raw = json.dumps(envelope).encode()

    result = process_soc_message(
        raw, message, settings=settings, store=store, engine=engine,
        object_store=objects, dlq=dlq,
    )

    assert result["quarantined"] is True
    assert result["reason_code"] == "mode_or_tenant_mismatch"
    assert not objects.verified
    assert not engine.calls
    assert len(dlq.messages) == 1
    assert "Bearer sensitive" not in json.dumps(dlq.messages[0][2])
    assert "payload" not in dlq.messages[0][2]


def test_transient_database_failure_propagates_for_offset_retry_not_dlq():
    settings = _settings("live")
    store, objects, dlq = Store(), Objects(), DLQ()
    engine = Engine(failure=OSError("temporary database connection failure"))
    message = Message()
    message.topic = settings.kafka_topic
    raw = json.dumps(_envelope("live")).encode()

    with pytest.raises(OSError, match="temporary database"):
        process_soc_message(
            raw, message, settings=settings, store=store, engine=engine,
            object_store=objects, dlq=dlq,
        )

    assert len(objects.verified) == 1
    assert dlq.messages == []
    assert store.audit_entries == []


def test_invalid_live_object_bucket_is_quarantined_before_engine_call():
    settings = _settings("live")
    store, objects, dlq, engine = Store(), Objects(), DLQ(), Engine()
    message = Message()
    message.topic = settings.kafka_topic
    envelope = _envelope("live")
    envelope["raw_object"]["bucket"] = "chain2wire-demo-raw"
    raw = json.dumps(envelope).encode()

    result = process_soc_message(
        raw, message, settings=settings, store=store, engine=engine,
        object_store=objects, dlq=dlq,
    )
    assert result["quarantined"] is True
    assert result["reason_code"] == "raw_object_wrong_tenant_bucket"
    assert objects.verified == []
    assert engine.calls == []



def test_demo_worker_completion_waits_for_distinct_durable_record_count(monkeypatch):
    settings = _settings("demo")
    store, objects, dlq, engine = Store(epoch=1), Objects(), DLQ(), Engine()
    message = Message()
    message.topic = settings.kafka_topic
    envelope = _envelope("demo", run_id="123e4567-e89b-12d3-a456-426614174000", epoch=1)
    envelope["sequence"] = 3
    envelope["total_records"] = 4
    raw = json.dumps(envelope).encode()

    result = process_soc_message(
        raw, message, settings=settings, store=store, engine=engine,
        object_store=objects, dlq=dlq,
    )

    assert result["quarantined"] is False
    assert len(engine.calls) == 1
    assert any(event[1] == "ingestion" for event in store.demo_events)
    assert store.completion_checks[0][1] == 4
    # The store decides from durable distinct event IDs; sequence alone cannot
    # mark the run complete while events from other partitions are outstanding.
    assert store.run_updates == []



class WorkerMessage:
    def __init__(self, mode: str):
        self.topic = f"chain2wire.{mode}.events.v1"
        self.partition = 2
        self.offset = 17
        self.value = json.dumps(_envelope(mode)).encode("utf-8")


class WorkerConsumer:
    def __init__(self, message, stop_event, *, seek_failure=None):
        self.message = message
        self.stop_event = stop_event
        self.seek_failure = seek_failure
        self.commits = 0
        self.seeks = []
        self.polls = 0
        self.closed = False

    def poll(self, **_kwargs):
        self.polls += 1
        if self.message is None:
            return {}
        message, self.message = self.message, None
        return {0: [message]}

    def commit(self):
        self.commits += 1
        self.stop_event.set()

    def seek(self, topic_partition, offset):
        self.seeks.append((topic_partition, offset))
        if self.seek_failure is not None:
            raise self.seek_failure
        self.stop_event.set()

    def close(self, **_kwargs):
        self.closed = True


@pytest.mark.parametrize("failure", [None, OSError("temporary PostgreSQL outage")])
def test_shared_soc_worker_uses_kafka_python_commit_and_seek_contract(monkeypatch, failure):
    settings = _settings("demo")
    store, objects, dlq = Store(epoch=1), Objects(), DLQ()
    engine = Engine(failure=failure)
    message = WorkerMessage("demo")
    stop = threading.Event()
    consumer = WorkerConsumer(message, stop)

    monkeypatch.setattr("services.soc.stream_worker.SharedSocEngine", lambda _store: engine)
    monkeypatch.setattr("services.soc.stream_worker.signal.signal", lambda *_args: None)

    run_stream_worker(
        settings=settings,
        store=store,
        consumer=consumer,
        dlq=dlq,
        object_store=objects,
        stop_event=stop,
        sleep=lambda _seconds: None,
    )

    if failure is None:
        assert consumer.commits == 1
        assert consumer.seeks == []
    else:
        assert consumer.commits == 0
        assert len(consumer.seeks) == 1
        topic_partition, offset = consumer.seeks[0]
        assert topic_partition.topic == message.topic
        assert topic_partition.partition == message.partition
        assert offset == message.offset
    assert consumer.closed


def test_shared_soc_worker_fails_stop_when_offset_rewind_fails(monkeypatch):
    settings = _settings("demo")
    store, objects, dlq = Store(epoch=1), Objects(), DLQ()
    engine = Engine(failure=OSError("temporary PostgreSQL outage"))
    message = WorkerMessage("demo")
    stop = threading.Event()
    consumer = WorkerConsumer(
        message,
        stop,
        seek_failure=OSError("broker connection lost during seek"),
    )

    monkeypatch.setattr("services.soc.stream_worker.SharedSocEngine", lambda _store: engine)
    monkeypatch.setattr("services.soc.stream_worker.signal.signal", lambda *_args: None)

    with pytest.raises(RuntimeError, match="cannot safely rewind"):
        run_stream_worker(
            settings=settings,
            store=store,
            consumer=consumer,
            dlq=dlq,
            object_store=objects,
            stop_event=stop,
            sleep=lambda _seconds: None,
        )

    assert stop.is_set()
    assert consumer.polls == 1
    assert consumer.commits == 0
    assert len(consumer.seeks) == 1
    assert consumer.seeks[0][1] == message.offset
    assert consumer.closed



def test_soc_stream_worker_closes_owned_object_store_when_consumer_construction_fails(monkeypatch):
    settings = _settings("demo")
    owned_objects = Objects()
    owned_objects.closed = False
    owned_objects.close = lambda: setattr(owned_objects, "closed", True)

    def fail_consumer(_settings):
        raise RuntimeError("SOC consumer construction failed")

    monkeypatch.setattr("services.soc.stream_worker.S3ObjectStore", lambda _settings: owned_objects)
    monkeypatch.setattr("services.soc.stream_worker.create_consumer", fail_consumer)
    monkeypatch.setattr("services.soc.stream_worker.signal.signal", lambda *_args: None)

    with pytest.raises(RuntimeError, match="SOC consumer construction failed"):
        run_stream_worker(
            settings=settings,
            store=Store(epoch=1),
            stop_event=threading.Event(),
        )

    assert owned_objects.closed is True
