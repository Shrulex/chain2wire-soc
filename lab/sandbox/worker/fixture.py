"""Baked-in synthetic package-hook behaviors for sandbox acceptance tests.

These fixtures contain no real malware, credentials, external C2 domains, or
arbitrary command execution. All network tests use documentation-only IP space
or the private, internal-only Docker sinkhole network.
"""
from __future__ import annotations

import json
import socket
import sys
import time
import urllib.error
import urllib.request


SYNTHETIC_BODY = b"CHAIN2WIRE_SYNTHETIC_EXFIL_FIXTURE_0001"


def emit(kind: str, **details: object) -> None:
    print(json.dumps({"fixture": kind, **details}, sort_keys=True), flush=True)


def run(fixture: str) -> int:
    if fixture == "benign":
        emit("benign", outcome="completed_without_network")
        return 0

    if fixture == "external_connect_attempt":
        attempted = False
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
                client.settimeout(1.0)
                attempted = True
                client.connect(("203.0.113.8", 4444))
        except OSError as exc:
            emit("external_connect_attempt", attempted=attempted, error=type(exc).__name__)
            return 0
        emit("external_connect_attempt", attempted=attempted, unexpectedly_connected=True)
        return 0

    if fixture == "sinkhole_connect_only":
        try:
            with socket.create_connection(("sinkhole", 8765), timeout=2.0):
                emit("sinkhole_connect_only", connected=True, application_bytes_sent=0)
                return 0
        except OSError as exc:
            emit("sinkhole_connect_only", connected=False, error=type(exc).__name__)
            return 0

    if fixture == "sinkhole_upload":
        request = urllib.request.Request(
            "http://sinkhole:8765/upload",
            data=SYNTHETIC_BODY,
            headers={"Content-Type": "application/octet-stream"},
            method="POST",
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=3.0) as response:
                emit(
                    "sinkhole_upload",
                    status=response.status,
                    synthetic_body_bytes=len(SYNTHETIC_BODY),
                )
                return 0
        except (OSError, urllib.error.URLError) as exc:
            emit("sinkhole_upload", failed=type(exc).__name__)
            return 0

    if fixture == "timeout":
        emit("timeout", outcome="sleeping")
        while True:
            time.sleep(1.0)

    emit("unknown_fixture", fixture=fixture)
    return 64


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(64)
    raise SystemExit(run(sys.argv[1]))
