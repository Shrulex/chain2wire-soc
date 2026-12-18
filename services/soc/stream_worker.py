"""Mode-aware SOC stream worker for the shared DEMO/LIVE engine."""
from __future__ import annotations

import hashlib
import json
import logging
import signal
import threading
import time
from typing import Any

from pydantic import ValidationError

from services.live.object_store import S3ObjectStore
from services.soc.engine import SharedSocEngine
from services.soc.kafka_io import create_consumer, SocKafkaPublisher
from services.soc.postgres_store import PostgresSocStore, SocRecordConflictError
from services.soc.runtime import SocModeSettings

logger = logging.getLogger("chain2wire.soc.stream_worker")
STOP = threading.Event()


class InvalidSocEnvelope(ValueError):
    """A broker envelope is invalid, malformed, or outside its configured mode."""


def _quarantine(
    raw_value: bytes,
    message: Any,
    envelope: Any,
    reason: str,
    *,
    settings: SocModeSettings,
    store: PostgresSocStore,
    dlq: Any,
) -> dict[str, Any]:
    data = envelope if isinstance(envelope, dict) else {}
    metadata = {
        "mode": settings.mode,
        "tenant_id": settings.tenant_id,
        "reason_code": reason[:80],
        "source_topic": str(getattr(message, "topic", "unknown"))[:128],
        "partition": int(getattr(message, "partition", -1)),
        "offset": int(getattr(message, "offset", -1)),
        "record_id": str(data.get("event_id", ""))[:128],
        "record_type": str(data.get("record_type", ""))[:64],
        "message_sha256": hashlib.sha256(raw_value).hexdigest(),
        "payload_bytes": len(raw_value),
    }
    dlq.send(
        settings.kafka_dlq_topic,
        key=f"{metadata['partition']}:{metadata['offset']}",
        value=metadata,
    ).get(timeout=15)
    store.audit("stream.quarantined", metadata, actor="stream_worker")
    run_id = data.get("run_id")
    # Do not trust the unvalidated run_id to create or mutate demo state.
    # Only update a run that already exists in the DEMO schema.
    if settings.mode == "demo" and isinstance(run_id, str) and hasattr(store, "get_demo_run"):
        existing_run = store.get_demo_run(run_id)
        if existing_run is not None:
            store.update_demo_run(
                run_id,
                status="FAILED",
                result={"reason_code": reason, "message_sha256": metadata["message_sha256"]},
            )
            store.record_demo_event(
                run_id, stage="quarantine", status="FAILED",
                payload={"reason_code": reason, "message_sha256": metadata["message_sha256"]},
            )
    return {"quarantined": True, "reason_code": reason}


def process_soc_message(
    raw_value: bytes,
    message: Any,
    *,
    settings: SocModeSettings,
    store: PostgresSocStore,
    engine: SharedSocEngine,
    object_store: Any,
    dlq: Any,
) -> dict[str, Any]:
    try:
        envelope = json.loads(raw_value)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        return _quarantine(
            raw_value, message, None, "message_json_invalid",
            settings=settings, store=store, dlq=dlq,
        )
    if not isinstance(envelope, dict):
        return _quarantine(
            raw_value, message, envelope, "message_not_object",
            settings=settings, store=store, dlq=dlq,
        )
    if envelope.get("mode") != settings.mode or envelope.get("tenant_id") != settings.tenant_id:
        return _quarantine(
            raw_value, message, envelope, "mode_or_tenant_mismatch",
            settings=settings, store=store, dlq=dlq,
        )
    record_type = envelope.get("record_type")
    record_id = envelope.get("event_id")
    payload = envelope.get("payload")
    if not isinstance(record_type, str) or not isinstance(record_id, str) or not isinstance(payload, dict):
        return _quarantine(
            raw_value, message, envelope, "record_envelope_invalid",
            settings=settings, store=store, dlq=dlq,
        )
    if (
        payload.get("event_id") != record_id
        and payload.get("verdict_id") != record_id
        and payload.get("candidate_id") != record_id
    ):
        return _quarantine(
            raw_value, message, envelope, "record_id_mismatch",
            settings=settings, store=store, dlq=dlq,
        )

    run_id = envelope.get("run_id")
    if settings.mode == "demo":
        if not isinstance(run_id, str) or not run_id:
            return _quarantine(raw_value, message, envelope, "demo_run_id_required", settings=settings, store=store, dlq=dlq)
        try:
            # Check the reset epoch before looking up evidence. Reset deliberately
            # deletes all DEMO object versions; stale broker messages are discarded
            # cleanly rather than being misreported as missing-evidence poison.
            if int(envelope.get("demo_epoch", -1)) != store.get_demo_epoch():
                store.audit(
                    "demo.stale_message_discarded",
                    {"run_id": run_id, "event_id": record_id, "envelope_epoch": envelope.get("demo_epoch")},
                    actor="stream_worker",
                )
                return {"stale": True}
        except (TypeError, ValueError):
            return _quarantine(raw_value, message, envelope, "demo_epoch_invalid", settings=settings, store=store, dlq=dlq)

    if getattr(message, "topic", settings.kafka_topic) != settings.kafka_topic:
        return _quarantine(raw_value, message, envelope, "source_topic_mismatch", settings=settings, store=store, dlq=dlq)

    raw_ref = envelope.get("raw_object")
    if not isinstance(raw_ref, dict):
        return _quarantine(raw_value, message, envelope, "raw_object_required", settings=settings, store=store, dlq=dlq)
    size_bytes = raw_ref.get("size_bytes")
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or not 1 <= size_bytes <= settings.max_event_bytes:
        return _quarantine(raw_value, message, envelope, "raw_object_size_invalid", settings=settings, store=store, dlq=dlq)
    if raw_ref.get("bucket") not in {settings.raw_bucket, settings.evidence_bucket}:
        return _quarantine(raw_value, message, envelope, "raw_object_wrong_tenant_bucket", settings=settings, store=store, dlq=dlq)
    try:
        object_store.verify(
            str(raw_ref["bucket"]),
            str(raw_ref["key"]),
            str(raw_ref["sha256"]),
            expected_size=size_bytes,
            max_bytes=settings.max_event_bytes,
        )
    except (KeyError, TypeError, ValueError, RuntimeError):
        return _quarantine(raw_value, message, envelope, "raw_object_integrity_check_failed", settings=settings, store=store, dlq=dlq)

    try:
        result = engine.ingest(record_type, payload)
    except (ValidationError, SocRecordConflictError, ValueError, TypeError):
        # Permanently invalid schemas and idempotency conflicts are poison
        # messages. Database/network/storage failures deliberately propagate so
        # the outer loop retains the broker offset and retries after recovery.
        return _quarantine(
            raw_value, message, envelope,
            "record_validation_or_idempotency_conflict",
            settings=settings, store=store, dlq=dlq,
        )

    if settings.mode == "demo":
        store.record_demo_event(
            run_id, stage="ingestion", status="COMPLETED",
            payload={
                "record_id": result["record_id"],
                "record_type": result["record_type"],
                "duplicate": result["duplicate"],
            },
        )
        if result.get("incident"):
            incident = result["incident"]
            decision = result["decision"] or {}
            graph = result["graph"] or {}
            attack_tags = envelope.get("attack_tags", [])
            store.record_demo_event(
                run_id, stage="provenance", status="VERIFIED_OR_REVIEW_REQUIRED",
                payload={
                    "incident_id": incident["incident_id"],
                    "edge_count": len(incident.get("edges", [])),
                    "graph_nodes": graph.get("record_count", 0) + graph.get("reference_node_count", 0),
                    "attack_tags": attack_tags,
                },
            )
            store.record_demo_event(
                run_id, stage="investigate_challenge_judge", status="COMPLETED",
                payload={
                    "final_verdict": decision.get("final_verdict"),
                    "confidence": decision.get("confidence"),
                    "dry_run_soar": {
                        "mode": "DRY_RUN",
                        "execution_performed": False,
                        "proposed_actions": ["collect_evidence", "notify_operator"],
                    },
                },
            )
        expected_records = envelope.get("total_records")
        if (
            isinstance(expected_records, int)
            and not isinstance(expected_records, bool)
            and 1 <= expected_records <= 100
        ):
            store.complete_demo_run_if_ready(
                run_id,
                expected_records=expected_records,
                result={
                    "last_record_id": result["record_id"],
                    "scenario_id": envelope.get("scenario_id"),
                    "incident_id": (result.get("incident") or {}).get("incident_id"),
                    "final_verdict": (result.get("decision") or {}).get("final_verdict"),
                    "attack_tags": envelope.get("attack_tags", []),
                    "dry_run_soar": {"execution_performed": False},
                },
            )
    return {"quarantined": False, **result}


def run_stream_worker(
    *,
    settings: SocModeSettings | None = None,
    store: PostgresSocStore | None = None,
    consumer: Any | None = None,
    dlq: Any | None = None,
    object_store: Any | None = None,
    stop_event: threading.Event | None = None,
    sleep: Any = time.sleep,
) -> None:
    config = settings or SocModeSettings.from_env()
    config.validate(role="worker")
    repository = store
    objects = object_store
    bus = consumer
    quarantine_bus = dlq
    owns_repository = store is None
    owns_object_store = object_store is None
    owned_dlq = dlq is None
    pipeline = None
    stop = stop_event if stop_event is not None else STOP

    def request_stop(_signal: int, _frame: Any) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    try:
        if repository is None:
            repository = PostgresSocStore(
                config.database_url, tenant=config.tenant_id, schema=config.database_schema
            )
        if objects is None:
            objects = S3ObjectStore(config)
        if bus is None:
            bus = create_consumer(config)
        if quarantine_bus is None:
            try:
                from kafka import KafkaProducer
                from shared.kafka_security import kafka_client_security_options
            except ImportError as exc:
                raise RuntimeError("kafka-python is required for SOC quarantine") from exc
            quarantine_bus = KafkaProducer(
                bootstrap_servers=config.kafka_bootstrap_servers.split(","),
                **kafka_client_security_options(config.kafka_bootstrap_servers),
                acks="all",
                retries=10,
                max_in_flight_requests_per_connection=1,
                key_serializer=lambda key: key.encode("utf-8"),
                value_serializer=lambda value: json.dumps(value, sort_keys=True).encode("utf-8"),
            )
        pipeline = SharedSocEngine(repository)
        objects.check()
        repository.check()
        logger.info("SOC stream worker started mode=%s topic=%s", config.mode, config.kafka_topic)
        while not stop.is_set():
            batches = bus.poll(timeout_ms=1000, max_records=1)
            messages = [item for records in batches.values() for item in records]
            if not messages:
                continue
            for message in messages:
                try:
                    process_soc_message(
                        message.value, message,
                        settings=config, store=repository, engine=pipeline,
                        object_store=objects, dlq=quarantine_bus,
                    )
                    # kafka-python commit() is synchronous and waits for the
                    # broker acknowledgement before the next poll.
                    bus.commit()
                except Exception:
                    logger.exception("SOC stream failure; retaining source offset")
                    try:
                        from kafka.structs import TopicPartition
                        bus.seek(TopicPartition(message.topic, message.partition), message.offset)
                    except Exception as seek_exc:
                        # Continuing after a failed rewind could let a later
                        # commit move the group offset past this unprocessed record.
                        logger.exception("SOC stream seek recovery failed; stopping worker")
                        stop.set()
                        raise RuntimeError(
                            "SOC stream worker cannot safely rewind the failed offset; stopping to prevent offset loss"
                        ) from seek_exc
                    sleep(2)
                    break
    finally:
        if bus is not None:
            try:
                try:
                    bus.close(autocommit=False)
                except TypeError:
                    bus.close()
            except Exception:
                logger.exception("could not close SOC Kafka consumer cleanly")
        if owned_dlq and quarantine_bus is not None:
            try:
                quarantine_bus.flush(timeout=15)
            except Exception:
                logger.exception("could not flush owned SOC quarantine producer")
            try:
                quarantine_bus.close(timeout=15)
            except Exception:
                logger.exception("could not close owned SOC quarantine producer")
        if owns_object_store and objects is not None:
            try:
                objects.close()
            except Exception:
                logger.exception("could not close owned SOC S3 object-store client")
        if owns_repository and repository is not None and hasattr(repository, "close"):
            try:
                repository.close()
            except Exception:
                logger.exception("could not close owned SOC PostgreSQL repository")
        logger.info("SOC stream worker stopped mode=%s", config.mode)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    run_stream_worker()
