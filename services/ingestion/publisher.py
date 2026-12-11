"""Optional Redpanda/Kafka publisher. No broker is required in CPU/mock mode."""
from __future__ import annotations

from typing import Protocol

from shared.kafka_security import kafka_client_security_options


class EventPublisher(Protocol):
    def publish(self, topic: str, event_id: str, payload_json: str) -> None: ...


class KafkaJsonPublisher:
    def __init__(self, bootstrap_servers: str):
        try:
            from kafka import KafkaProducer
        except ImportError as exc:
            raise RuntimeError(
                "kafka-python is required when KAFKA_BOOTSTRAP is configured"
            ) from exc

        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers.split(","),
            **kafka_client_security_options(bootstrap_servers),
            acks="all",
            retries=3,
            max_in_flight_requests_per_connection=1,
            key_serializer=lambda key: key.encode("utf-8"),
            value_serializer=lambda value: value.encode("utf-8"),
        )

    def publish(self, topic: str, event_id: str, payload_json: str) -> None:
        self._producer.send(topic, key=event_id, value=payload_json).get(timeout=10)

    def close(self) -> None:
        self._producer.flush(timeout=10)
        self._producer.close(timeout=10)
