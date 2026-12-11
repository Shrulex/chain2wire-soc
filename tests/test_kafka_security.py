from __future__ import annotations

from pathlib import Path

import pytest

from shared.kafka_security import (
    KafkaSecurityConfigurationError,
    kafka_client_security_options,
)


def test_plaintext_is_permitted_only_for_loopback_bootstrap_hosts():
    assert kafka_client_security_options(
        "127.0.0.1:9092",
        environ={"KAFKA_SECURITY_PROTOCOL": "PLAINTEXT"},
    ) == {"security_protocol": "PLAINTEXT"}
    assert kafka_client_security_options(
        "localhost:9092,[::1]:9093",
        environ={"KAFKA_SECURITY_PROTOCOL": "PLAINTEXT"},
    ) == {"security_protocol": "PLAINTEXT"}


@pytest.mark.parametrize("bootstrap", ["redpanda:9092", "broker.internal:9092", "192.0.2.10:9092"])
def test_plaintext_to_remote_broker_fails_closed(bootstrap):
    with pytest.raises(KafkaSecurityConfigurationError, match="refusing plaintext"):
        kafka_client_security_options(
            bootstrap,
            environ={"KAFKA_SECURITY_PROTOCOL": "PLAINTEXT"},
        )


def test_remote_plaintext_requires_explicit_dangerous_override():
    result = kafka_client_security_options(
        "redpanda:9092",
        environ={
            "KAFKA_SECURITY_PROTOCOL": "PLAINTEXT",
            "KAFKA_ALLOW_INSECURE_REMOTE": "true",
        },
    )
    assert result["security_protocol"] == "PLAINTEXT"


def test_ssl_requires_existing_ca_certificate_and_client_identity(tmp_path: Path):
    ca = tmp_path / "ca.crt"
    cert = tmp_path / "client.crt"
    key = tmp_path / "client.key"
    for item in (ca, cert, key):
        item.write_text("not-a-real-certificate", encoding="utf-8")
    options = kafka_client_security_options(
        "redpanda:9092",
        environ={
            "KAFKA_SECURITY_PROTOCOL": "SSL",
            "KAFKA_SSL_CAFILE": str(ca),
            "KAFKA_SSL_CERTFILE": str(cert),
            "KAFKA_SSL_KEYFILE": str(key),
        },
    )
    assert options == {
        "security_protocol": "SSL",
        "ssl_cafile": str(ca),
        "ssl_certfile": str(cert),
        "ssl_keyfile": str(key),
        "ssl_check_hostname": True,
    }


def test_ssl_rejects_missing_or_nonexistent_certificate_paths(tmp_path: Path):
    with pytest.raises(KafkaSecurityConfigurationError, match="KAFKA_SSL_CAFILE is required"):
        kafka_client_security_options(
            "redpanda:9092",
            environ={"KAFKA_SECURITY_PROTOCOL": "SSL"},
        )
    with pytest.raises(KafkaSecurityConfigurationError, match="does not point to a readable file"):
        kafka_client_security_options(
            "redpanda:9092",
            environ={
                "KAFKA_SECURITY_PROTOCOL": "SSL",
                "KAFKA_SSL_CAFILE": str(tmp_path / "missing-ca.crt"),
                "KAFKA_SSL_CERTFILE": str(tmp_path / "client.crt"),
                "KAFKA_SSL_KEYFILE": str(tmp_path / "client.key"),
            },
        )


def test_unknown_protocol_is_rejected():
    with pytest.raises(KafkaSecurityConfigurationError, match="must be PLAINTEXT or SSL"):
        kafka_client_security_options(
            "localhost:9092",
            environ={"KAFKA_SECURITY_PROTOCOL": "SASL_SSL"},
        )
