"""Fail-closed Kafka client TLS configuration shared by publishers and relays."""
from __future__ import annotations

import ipaddress
import os
from pathlib import Path
from typing import Iterable, Mapping


class KafkaSecurityConfigurationError(ValueError):
    """Kafka transport security is missing, malformed or unsafe."""


def _hosts(bootstrap_servers: str | Iterable[str]) -> list[str]:
    values = (
        bootstrap_servers.split(",")
        if isinstance(bootstrap_servers, str)
        else list(bootstrap_servers)
    )
    hosts: list[str] = []
    for value in values:
        server = str(value).strip()
        if not server:
            continue
        if server.startswith("["):
            end = server.find("]")
            if end < 0:
                raise KafkaSecurityConfigurationError("invalid bracketed IPv6 Kafka bootstrap address")
            host = server[1:end]
        else:
            host = server.rsplit(":", 1)[0] if server.count(":") == 1 else server
        host = host.strip().strip("[]").rstrip(".").casefold()
        if not host:
            raise KafkaSecurityConfigurationError("Kafka bootstrap address has no hostname")
        hosts.append(host)
    if not hosts:
        raise KafkaSecurityConfigurationError("at least one Kafka bootstrap address is required")
    return hosts


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def kafka_client_security_options(
    bootstrap_servers: str | Iterable[str],
    *,
    environ: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Return kafka-python TLS options, rejecting remote plaintext by default.

    PLAINTEXT is retained only for a broker explicitly bound to loopback, which
    keeps isolated CPU tests and single-host development usable. Container or
    remote service DNS names must use SSL/mTLS.
    """
    env = os.environ if environ is None else environ
    hosts = _hosts(bootstrap_servers)
    protocol = str(env.get("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT")).strip().upper()

    if protocol == "PLAINTEXT":
        allow_remote = str(env.get("KAFKA_ALLOW_INSECURE_REMOTE", "")).strip().lower() in {
            "1", "true", "yes", "on"
        }
        if not all(_is_loopback(host) for host in hosts) and not allow_remote:
            raise KafkaSecurityConfigurationError(
                "refusing plaintext Kafka to a non-loopback broker; configure "
                "KAFKA_SECURITY_PROTOCOL=SSL and CA/client certificate/key paths"
            )
        return {"security_protocol": "PLAINTEXT"}

    if protocol != "SSL":
        raise KafkaSecurityConfigurationError(
            "KAFKA_SECURITY_PROTOCOL must be PLAINTEXT or SSL"
        )

    required = {
        "ssl_cafile": "KAFKA_SSL_CAFILE",
        "ssl_certfile": "KAFKA_SSL_CERTFILE",
        "ssl_keyfile": "KAFKA_SSL_KEYFILE",
    }
    resolved: dict[str, str] = {}
    for option, variable in required.items():
        raw_path = str(env.get(variable, "")).strip()
        if not raw_path:
            raise KafkaSecurityConfigurationError(
                f"{variable} is required when KAFKA_SECURITY_PROTOCOL=SSL"
            )
        path = Path(raw_path).expanduser()
        if not path.is_file():
            raise KafkaSecurityConfigurationError(
                f"{variable} does not point to a readable file"
            )
        resolved[option] = str(path)

    return {
        "security_protocol": "SSL",
        **resolved,
        "ssl_check_hostname": True,
    }
