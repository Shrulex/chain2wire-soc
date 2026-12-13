"""Verify that a mode-scoped API certificate cannot write another topic."""
from __future__ import annotations

import json
import secrets
import sys
from typing import Any

from kafka import KafkaProducer
from kafka.errors import TopicAuthorizationFailedError

from shared.kafka_security import kafka_client_security_options


def _is_topic_denial(error: BaseException) -> bool:
    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, TopicAuthorizationFailedError):
            return True
        current = current.__cause__ or current.__context__
    return False


def verify(mode: str) -> dict[str, Any]:
    selected = mode.strip().lower()
    if selected == "demo":
        bootstrap = "redpanda:9092"
        topics = ("chain2wire.live.events.v1", "chain2wire.demo.quarantine.v1")
    elif selected == "live":
        bootstrap = "redpanda:9092"
        topics = ("chain2wire.demo.events.v1", "chain2wire.live.quarantine.v1")
    else:
        raise ValueError("mode must be demo or live")

    producer = KafkaProducer(
        bootstrap_servers=bootstrap.split(","),
        **kafka_client_security_options(bootstrap),
        acks="all",
        retries=0,
        request_timeout_ms=10_000,
        max_block_ms=12_000,
        key_serializer=lambda value: value.encode("utf-8"),
        value_serializer=lambda value: value.encode("utf-8"),
    )
    denied: list[str] = []
    nonce = secrets.token_hex(8)
    try:
        for topic in topics:
            future = producer.send(
                topic,
                key=f"chain2wire-acl-probe-{selected}-{nonce}",
                value=json.dumps({
                    "kind": "authorization-probe",
                    "mode": selected,
                    "nonce": nonce,
                }, separators=(",", ":")),
            )
            try:
                future.get(timeout=12)
            except Exception as exc:
                if not _is_topic_denial(exc):
                    raise RuntimeError(
                        f"{selected} API identity failed for {topic} for a reason "
                        f"other than an explicit TopicAuthorizationFailed denial: "
                        f"{type(exc).__name__}: {exc}"
                    ) from exc
                denied.append(topic)
            else:
                raise RuntimeError(
                    f"{selected} API identity unexpectedly wrote to forbidden topic {topic}"
                )
    finally:
        producer.close(timeout=5)

    if set(denied) != set(topics):
        raise RuntimeError("not every forbidden topic was explicitly denied")
    return {
        "passed": True,
        "mode": selected.upper(),
        "identity": f"chain2wire-{selected}-api",
        "forbidden_topics": list(topics),
        "denied_topics": denied,
        "denial_type": "TopicAuthorizationFailed",
    }


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m eval.verify_kafka_acl_denial demo|live")
    print(json.dumps(verify(sys.argv[1]), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
