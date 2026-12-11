from __future__ import annotations

import pytest

from shared.kafka_security import kafka_security_options


def test_ingest_and_relay_use_sasl_ssl_and_independent_credentials(tmp_path, monkeypatch):
    ca = tmp_path / "ca.crt"
    ca.write_text("test-ca")
    for role, name, password in (
        ("INGEST", "writer", "writer-secret"),
        ("RELAY", "consumer", "consumer-secret"),
    ):
        monkeypatch.setenv(f"KAFKA_{role}_USERNAME", name)
        monkeypatch.setenv(f"KAFKA_{role}_PASSWORD", password)
        monkeypatch.setenv(f"KAFKA_{role}_CA_FILE", str(ca))
        options = kafka_security_options(role)
        assert options == {
            "security_protocol": "SASL_SSL",
            "sasl_mechanism": "SCRAM-SHA-256",
            "sasl_plain_username": name,
            "sasl_plain_password": password,
            "ssl_cafile": str(ca),
            "ssl_check_hostname": True,
        }


@pytest.mark.parametrize("field", ["USERNAME", "PASSWORD", "CA_FILE"])
def test_missing_credentials_fail_closed(tmp_path, monkeypatch, field):
    ca = tmp_path / "ca.crt"
    ca.write_text("test-ca")
    monkeypatch.setenv("KAFKA_INGEST_USERNAME", "writer")
    monkeypatch.setenv("KAFKA_INGEST_PASSWORD", "secret")
    monkeypatch.setenv("KAFKA_INGEST_CA_FILE", str(ca))
    monkeypatch.delenv("KAFKA_INGEST_" + field, raising=False)
    with pytest.raises(RuntimeError, match="plaintext Kafka connections are not supported"):
        kafka_security_options("INGEST")


def test_missing_ca_file_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("KAFKA_RELAY_USERNAME", "consumer")
    monkeypatch.setenv("KAFKA_RELAY_PASSWORD", "secret")
    monkeypatch.setenv("KAFKA_RELAY_CA_FILE", str(tmp_path / "missing-ca.crt"))
    with pytest.raises(RuntimeError, match="does not exist"):
        kafka_security_options("RELAY")
