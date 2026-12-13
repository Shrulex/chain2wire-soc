"""Verify API/worker Kafka principals cannot cross the DEMO/LIVE topic boundary."""
from __future__ import annotations

import json
import secrets
from pathlib import Path

from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import (
    GroupAuthorizationFailedError,
    TopicAuthorizationFailedError,
)

BROKER = "localhost:19092"
CA = ".local-secrets/kafka/ca.crt"
KEYS = {
    "DEMO": (".local-secrets/kafka/chain2wire-demo-api.crt", ".local-secrets/kafka/chain2wire-demo-api.key"),
    "LIVE": (".local-secrets/kafka/chain2wire-live-api.crt", ".local-secrets/kafka/chain2wire-live-api.key"),
}


def producer(mode: str) -> KafkaProducer:
    cert, key = KEYS[mode]
    if not all(Path(path).is_file() for path in (CA, cert, key)):
        raise RuntimeError(f"Missing short-lived {mode} Kafka test certificate")
    return KafkaProducer(
        bootstrap_servers=[BROKER],
        security_protocol="SSL",
        ssl_cafile=CA,
        ssl_certfile=cert,
        ssl_keyfile=key,
        api_version_auto_timeout_ms=10000,
        request_timeout_ms=10000,
        max_block_ms=12000,
        retries=0,
        acks=1,
    )


def assert_write_denied(identity: str, opposite_topic: str) -> None:
    client = producer(identity)
    try:
        future = client.send(
            opposite_topic,
            value=("chain2wire-cross-mode-probe:" + secrets.token_hex(16)).encode(),
        )
        try:
            future.get(timeout=15)
        except TopicAuthorizationFailedError:
            return
        raise RuntimeError(
            f"{identity} API principal unexpectedly wrote to {opposite_topic}"
        )
    finally:
        client.close(timeout=5)


def assert_group_denied(identity: str, opposite_topic: str, group: str) -> None:
    cert, key = KEYS[identity]
    consumer = KafkaConsumer(
        bootstrap_servers=[BROKER],
        security_protocol="SSL",
        ssl_cafile=CA,
        ssl_certfile=cert,
        ssl_keyfile=key,
        group_id=group,
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        consumer_timeout_ms=5000,
        request_timeout_ms=10000,
        api_version_auto_timeout_ms=10000,
    )
    try:
        consumer.subscribe([opposite_topic])
        consumer.poll(timeout_ms=5000)
    except (TopicAuthorizationFailedError, GroupAuthorizationFailedError):
        return
    finally:
        consumer.close(autocommit=False)
    raise RuntimeError(
        f"{identity} consumer unexpectedly accessed {opposite_topic} with group {group}"
    )


def main() -> None:
    checks = [
        ("DEMO", "chain2wire.live.events.v1", "chain2wire-live-worker-v1"),
        ("LIVE", "chain2wire.demo.events.v1", "chain2wire-demo-worker-v1"),
    ]
    for identity, topic, group in checks:
        assert_write_denied(identity, topic)
        assert_group_denied(identity, topic, group)
    print(json.dumps({
        "passed": True,
        "write_cross_mode_denied": 2,
        "consumer_topic_or_group_cross_mode_denied": 2,
        "broker": BROKER,
        "principals": ["CN=chain2wire-demo-api", "CN=chain2wire-live-api"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
