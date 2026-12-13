"""Kafka producer and consumer factories for the tenant-scoped SOC stream."""
from __future__ import annotations

import json
from typing import Any

from shared.kafka_security import kafka_client_security_options


class SocKafkaPublisher:
    def __init__(self, settings: Any, producer: Any | None = None) -> None:
        if producer is None:
            try:
                from kafka import KafkaProducer
            except ImportError as exc:
                raise RuntimeError("kafka-python is required for the SOC stream") from exc
            producer = KafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
                **kafka_client_security_options(settings.kafka_bootstrap_servers),
                acks="all",
                retries=10,
                max_in_flight_requests_per_connection=1,
                key_serializer=lambda value: value.encode("utf-8"),
                value_serializer=lambda value: json.dumps(
                    value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                ).encode("utf-8"),
            )
        self.producer = producer
        self.settings = settings

    def publish(self, event_id: str, envelope: dict[str, Any]) -> None:
        self.producer.send(self.settings.kafka_topic, key=event_id, value=envelope).get(timeout=20)

    def publish_quarantine(self, key: str, envelope: dict[str, Any]) -> None:
        self.producer.send(self.settings.kafka_dlq_topic, key=key, value=envelope).get(timeout=20)

    def close(self) -> None:
        self.producer.flush(timeout=15)
        self.producer.close(timeout=15)


def create_consumer(settings: Any, *, consumer: Any | None = None) -> Any:
    if consumer is not None:
        return consumer
    try:
        from kafka import KafkaConsumer
    except ImportError as exc:
        raise RuntimeError("kafka-python is required for the SOC stream worker") from exc
    return KafkaConsumer(
        settings.kafka_topic,
        bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
        **kafka_client_security_options(settings.kafka_bootstrap_servers),
        group_id=f"chain2wire-{settings.mode}-soc-engine-v1",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        max_poll_records=1,
        max_poll_interval_ms=120_000,
        consumer_timeout_ms=0,
    )
