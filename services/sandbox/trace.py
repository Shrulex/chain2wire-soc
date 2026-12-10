"""Small, conservative parser for the connect-only strace evidence stream."""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass


_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_CONNECT_RE = re.compile(
    r"connect\(",
)
_IPV4_RE = re.compile(
    r"sin_port=htons\((?P<port>\d+)\).*?"
    r"sin_addr=inet_addr\(\"(?P<ip>[^\"]+)\"\)",
)
_IPV6_RE = re.compile(
    r"sin6_port=htons\((?P<port>\d+)\).*?"
    r"inet_pton\(AF_INET6,\s*\"(?P<ip>[^\"]+)\"",

)
_RESULT_RE = re.compile(r"\)\s+=\s+(?P<result>0|-1\s+[A-Z0-9_]+)")


@dataclass(frozen=True, slots=True)
class ConnectObservation:
    endpoint: str
    result: str
    succeeded: bool


def parse_connect_trace(trace_text: str) -> list[ConnectObservation]:
    """Extract attempted and successful connect() calls.

    The parser records connect attempts only. The controller corroborates pending
    internal connects with sinkhole accept logs and confirms data transfer only
    from independent sinkhole-side byte evidence.
    """
    clean = _ANSI_RE.sub("", trace_text)
    observations: list[ConnectObservation] = []

    for line in clean.splitlines():
        if not _CONNECT_RE.search(line):
            continue
        result_match = _RESULT_RE.search(line)
        result = result_match.group("result") if result_match else "unknown"
        address_match = _IPV4_RE.search(line) or _IPV6_RE.search(line)
        if not address_match:
            # Ignore AF_UNIX IPC; this verifier measures network endpoints only.
            continue
        ip = ipaddress.ip_address(address_match.group("ip"))
        port = int(address_match.group("port"))
        endpoint = f"[{ip.compressed}]:{port}" if ip.version == 6 else f"{ip.compressed}:{port}"
        if endpoint == "127.0.0.11:53":
            # Docker's embedded DNS resolver is infrastructure, not an app destination.
            continue
        observations.append(
            ConnectObservation(
                endpoint=endpoint,
                result=result,
                succeeded=result == "0",
            )
        )
    return observations
