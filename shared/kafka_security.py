"""Fail-closed Kafka SASL/TLS client settings shared by all project services."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

KafkaRole = Literal["INGEST", "RELAY"]


def kafka_security_options(role: KafkaRole) -> dict[str, str]:
    """Return SCRAM-SHA-256 over TLS settings for the named service principal."""
    if role not in {"INGEST", "RELAY"}:
        raise ValueError("Kafka role must be INGEST or RELAY")
    prefix = "KAFKA_" + role
    username = os.getenv(prefix + "_USERNAME", "").strip()
    password = os.getenv(prefix + "_PASSWORD", "")
    ca_file = os.getenv(prefix + "_CA_FILE", "").strip()
    if not username or not password or not ca_file:
        raise RuntimeError(
            f"{prefix}_USERNAME, {prefix}_PASSWORD and {prefix}_CA_FILE are required; "
            "plaintext Kafka connections are not supported"
        )
    ca_path = Path(ca_file)
    if not ca_path.is_file():
        raise RuntimeError(f"{prefix}_CA_FILE does not exist or is not a file")
    return {
        "security_protocol": "SASL_SSL",
        "sasl_mechanism": "SCRAM-SHA-256",
        "sasl_plain_username": username,
        "sasl_plain_password": password,
        "ssl_cafile": str(ca_path),
        "ssl_check_hostname": True,
    }
