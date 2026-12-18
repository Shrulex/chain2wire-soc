"""At-least-once relay from the ingestion topics into the SOC evidence API.

The relay stores typed source events only. It deliberately does not create
incidents or triage raw PR/build/Zeek/drift records: those steps require
separate, explicitly linked detector alerts and verifier evidence.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from pydantic import ValidationError

from services.soc.models import parse_soc_record
from shared.kafka_security import kafka_client_security_options


TOPIC_RECORD_TYPES = {
    "pr.events": "pull_request",
    "build.events": "build_scenario",
    "zeek.flows": "zeek_connection",
    "wire.drift": "flow_drift_observation",
    "security.telemetry": "security_telemetry",
    "security.sigma.matches": "sigma_rule_match",
}
DEFAULT_DLQ_TOPIC = "chain2wire.soc.quarantine"
MAX_EVENT_BYTES = 1_048_576
MAX_REASON_LENGTH = 300
logger = logging.getLogger("chain2wire.soc.relay")


class InvalidRelayMessage(ValueError):
    """A broker message is not a supported, schema-valid SOC source record."""


class NonRetryableDeliveryError(RuntimeError):
    """The SOC API rejected a valid record permanently (HTTP 4xx)."""

    def __init__(self, status_code: int):
        self.status_code = status_code
        super().__init__(f"SOC API rejected the record with HTTP {status_code}")


class RetryableDeliveryError(RuntimeError):
    """The SOC API is unavailable or returned a retryable response."""


def build_record_request(topic: str, raw_value: bytes) -> dict[str, Any]:
    """Validate a broker message and return a sanitized SOC RecordInput body."""
    if topic not in TOPIC_RECORD_TYPES:
        raise InvalidRelayMessage("unsupported source topic")
    if not isinstance(raw_value, (bytes, bytearray)):
        raise InvalidRelayMessage("message value must be bytes")
    raw = bytes(raw_value)
    if len(raw) > MAX_EVENT_BYTES:
        raise InvalidRelayMessage("message exceeds the 1 MiB relay limit")
    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        raise InvalidRelayMessage("message is not valid JSON") from None
    if not isinstance(payload, dict):
        raise InvalidRelayMessage("message JSON must be an object")

    record_type = TOPIC_RECORD_TYPES[topic]
    try:
        record = parse_soc_record(record_type, payload)
    except (ValidationError, ValueError, TypeError) as exc:
        if isinstance(exc, ValidationError):
            detail = f"schema validation failed ({len(exc.errors())} errors)"
        else:
            detail = "record does not match the SOC schema"
        raise InvalidRelayMessage(detail) from None

    # Forward only the strict, schema-validated representation. Unknown input
    # fields can never be copied into the SOC store by this relay.
    return {
        "record_type": record_type,
        "payload": record.model_dump(mode="json"),
    }


def _message_metadata(message: Any, reason: str) -> dict[str, Any]:
    """Build a privacy-conscious quarantine envelope; never copy raw payload."""
    raw = message.value if isinstance(message.value, (bytes, bytearray)) else b""
    digest = hashlib.sha256(bytes(raw)).hexdigest()
    event_id = None
    try:
        decoded = json.loads(raw)
        if isinstance(decoded, dict) and isinstance(decoded.get("event_id"), str):
            candidate = decoded["event_id"].strip()
            event_id = candidate[:128] or None
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError) as parse_exc:
        event_id = None
        logger.debug("quarantine event ID omitted because input is not valid JSON (%s)", type(parse_exc).__name__)

    topic = str(getattr(message, "topic", "unknown"))[:128]
    return {
        "source_topic": topic,
        "source_partition": int(getattr(message, "partition", -1)),
        "source_offset": int(getattr(message, "offset", -1)),
        "record_type": TOPIC_RECORD_TYPES.get(topic),
        "event_id": event_id,
        "payload_sha256": digest,
        "payload_bytes": len(raw),
        "failure_reason": str(reason)[:MAX_REASON_LENGTH],
    }


def _validate_soc_base_url(base_url: str) -> str:
    value = base_url.strip().rstrip("/")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("SOC_API_URL must be an http(s) base URL without credentials, query, or fragment")
    return value


def post_record_to_soc(
    record_input: dict[str, Any],
    *,
    base_url: str,
    timeout_seconds: float = 5.0,
    api_token: str | None = None,
    allow_insecure_http: bool = False,
) -> None:
    """POST one validated record; classify 4xx as permanent and other errors as retryable."""
    validated_base = _validate_soc_base_url(base_url)
    if api_token and urlsplit(validated_base).scheme != "https" and not allow_insecure_http:
        raise ValueError("SOC_API_TOKEN requires HTTPS unless SOC_API_ALLOW_INSECURE_HTTP is explicitly enabled")
    url = validated_base + "/api/v1/records"
    body = json.dumps(
        record_input, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_token:
        headers["Authorization"] = "Bearer " + api_token
    request = Request(url, data=body, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            status_code = int(response.status)
    except HTTPError as exc:
        status_code = int(exc.code)
        if 400 <= status_code < 500 and status_code not in {408, 425, 429}:
            raise NonRetryableDeliveryError(status_code) from None
        raise RetryableDeliveryError(
            f"SOC API returned retryable HTTP {status_code}"
        ) from None
    except (URLError, TimeoutError, OSError) as exc:
        # Do not include URLs, request bodies, or low-level exception text in logs.
        raise RetryableDeliveryError(
            f"SOC API connection failed ({type(exc).__name__})"
        ) from None

    if not 200 <= status_code < 300:
        if 400 <= status_code < 500 and status_code not in {408, 425, 429}:
            raise NonRetryableDeliveryError(status_code)
        raise RetryableDeliveryError(f"SOC API returned retryable HTTP {status_code}")


def relay_message(
    message: Any,
    *,
    deliver: Callable[[dict[str, Any]], None],
    quarantine: Callable[[dict[str, Any]], None],
    commit: Callable[[], None],
) -> str:
    """Deliver or quarantine one message, committing only after durable handling.

    Retryable delivery failures and quarantine-publication failures propagate;
    the caller must leave the source offset uncommitted.
    """
    try:
        record_input = build_record_request(message.topic, message.value)
    except InvalidRelayMessage as exc:
        quarantine(_message_metadata(message, str(exc)))
        commit()
        return "quarantined"

    try:
        deliver(record_input)
    except NonRetryableDeliveryError as exc:
        quarantine(_message_metadata(message, str(exc)))
        commit()
        return "quarantined"

    # SOC persistence (or successful duplicate acknowledgement) must precede
    # the Kafka offset commit. A crash between these steps causes a safe replay.
    commit()
    return "delivered"


def _commit_source_offset(consumer: Any, topic_partition: Any, offset: int) -> None:
    """Commit only the message just handled, never other buffered partitions."""
    try:
        from kafka.structs import OffsetAndMetadata
    except ImportError as exc:
        raise RuntimeError("kafka-python is required to commit relay offsets") from exc
    next_offset = int(offset) + 1
    # kafka-python 2.3+ requires leader_epoch as an integer. Kafka's
    # unknown-epoch sentinel is -1; None cannot be encoded in the OffsetCommit
    # Int32 field. Retain compatibility with older two-field releases.
    try:
        committed_offset = OffsetAndMetadata(next_offset, "", -1)
    except TypeError:
        committed_offset = OffsetAndMetadata(next_offset, "")
    consumer.commit({topic_partition: committed_offset})


def run_relay(
    consumer: Any,
    producer: Any,
    *,
    soc_api_url: str,
    dlq_topic: str = DEFAULT_DLQ_TOPIC,
    request_timeout_seconds: float = 5.0,
    retry_delay_seconds: float = 3.0,
    stop_event: Any | None = None,
    soc_api_token: str | None = None,
    allow_insecure_http: bool = False,
) -> None:
    """Consume with one in-flight message and at-least-once delivery semantics."""
    base_url = _validate_soc_base_url(soc_api_url)

    def deliver(record_input: dict[str, Any]) -> None:
        post_record_to_soc(
            record_input,
            base_url=base_url,
            timeout_seconds=request_timeout_seconds,
            api_token=soc_api_token,
            allow_insecure_http=allow_insecure_http,
        )

    def quarantine(envelope: dict[str, Any]) -> None:
        encoded = json.dumps(
            envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        key_value = envelope.get("event_id") or envelope["payload_sha256"]
        producer.send(
            dlq_topic,
            key=str(key_value).encode("utf-8"),
            value=encoded,
        ).get(timeout=10)

    while stop_event is None or not stop_event.is_set():
        batches = consumer.poll(timeout_ms=1000, max_records=1)
        for topic_partition, messages in batches.items():
            for message in messages:
                try:
                    result = relay_message(
                        message,
                        deliver=deliver,
                        quarantine=quarantine,
                        commit=lambda: _commit_source_offset(
                            consumer, topic_partition, message.offset
                        ),
                    )
                    logger.info(
                        "relay message handled",
                        extra={
                            "relay_result": result,
                            "source_topic": message.topic,
                            "source_partition": message.partition,
                            "source_offset": message.offset,
                        },
                    )
                except Exception as exc:
                    # No offset is committed on transient SOC errors, broker
                    # failures, or commit errors. Seek explicitly so the same
                    # record is retried rather than continuing past the gap.
                    logger.warning(
                        "relay message not acknowledged; retrying topic=%s partition=%s offset=%s error_type=%s",
                        message.topic,
                        message.partition,
                        message.offset,
                        type(exc).__name__,
                        extra={
                            "source_topic": message.topic,
                            "source_partition": message.partition,
                            "source_offset": message.offset,
                            "error_type": type(exc).__name__,
                        },
                    )
                    consumer.seek(topic_partition, message.offset)
                    if stop_event is None:
                        time.sleep(retry_delay_seconds)
                    else:
                        stop_event.wait(retry_delay_seconds)


def main() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    bootstrap = os.getenv("KAFKA_BOOTSTRAP", "").strip()
    soc_api_url = os.getenv("SOC_API_URL", "").strip()
    if not bootstrap:
        raise SystemExit("KAFKA_BOOTSTRAP is required")
    if not soc_api_url:
        raise SystemExit("SOC_API_URL is required")

    configured_topics = tuple(
        item.strip()
        for item in os.getenv(
            "SOC_RELAY_TOPICS", ",".join(TOPIC_RECORD_TYPES)
        ).split(",")
        if item.strip()
    )
    unknown_topics = sorted(set(configured_topics) - set(TOPIC_RECORD_TYPES))
    if not configured_topics or unknown_topics:
        raise SystemExit(f"unsupported or empty SOC_RELAY_TOPICS: {unknown_topics}")

    try:
        from kafka import KafkaConsumer, KafkaProducer
    except ImportError as exc:
        raise SystemExit("kafka-python is required to run the SOC relay") from exc

    consumer = KafkaConsumer(
        *configured_topics,
        bootstrap_servers=[item.strip() for item in bootstrap.split(",")],
        **kafka_client_security_options(bootstrap),
        group_id=os.getenv("SOC_RELAY_GROUP_ID", "chain2wire-soc-relay-v1"),
        enable_auto_commit=False,
        auto_offset_reset=os.getenv("SOC_RELAY_OFFSET_RESET", "earliest"),
        max_poll_records=1,
    )
    producer = KafkaProducer(
        bootstrap_servers=[item.strip() for item in bootstrap.split(",")],
        **kafka_client_security_options(bootstrap),
        acks="all",
        retries=3,
        max_in_flight_requests_per_connection=1,
    )
    try:
        run_relay(
            consumer,
            producer,
            soc_api_url=soc_api_url,
            dlq_topic=os.getenv("SOC_RELAY_DLQ_TOPIC", DEFAULT_DLQ_TOPIC),
            request_timeout_seconds=float(
                os.getenv("SOC_RELAY_REQUEST_TIMEOUT_SECONDS", "5")
            ),
            retry_delay_seconds=float(
                os.getenv("SOC_RELAY_RETRY_DELAY_SECONDS", "3")
            ),
            soc_api_token=os.getenv("SOC_API_TOKEN", "").strip() or None,
            allow_insecure_http=os.getenv("SOC_API_ALLOW_INSECURE_HTTP", "").strip().lower()
            in {"1", "true", "yes", "on"},
        )
    except KeyboardInterrupt:
        logger.info("SOC relay shutdown requested")
    finally:
        consumer.close()
        producer.flush(timeout=10)
        producer.close(timeout=10)


if __name__ == "__main__":
    main()
