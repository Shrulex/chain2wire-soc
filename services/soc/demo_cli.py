"""CLI for the isolated interactive examiner DEMO.

Only synthetic inert scenarios can be published. Each command verifies the
backend mode/tenant, and reset uses a separate credential from scenario writes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class DemoCliError(RuntimeError):
    """A DEMO CLI request failed validation, transport, or API execution."""


def _base_url() -> str:
    raw = os.getenv("DEMO_SOC_API_BASE_URL", "http://127.0.0.1:8002").strip()
    parsed = urllib.parse.urlparse(raw)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise DemoCliError("DEMO_SOC_API_BASE_URL must be an absolute HTTP(S) URL")
    if parsed.scheme != "https" and not local:
        raise DemoCliError("DEMO CLI refuses remote non-HTTPS endpoints")
    return raw.rstrip("/")


def _request(path: str, *, token_name: str, method: str = "GET", timeout: float = 12.0) -> dict[str, Any]:
    token = os.getenv(token_name, "").strip()
    if len(token) < 32:
        raise DemoCliError(f"{token_name} must be configured with at least 32 characters")
    request = urllib.request.Request(
        _base_url() + path,
        method=method,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        data=b"{}" if method == "POST" else None,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(2 * 1024 * 1024))
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read(8192).decode("utf-8", errors="replace")
        except Exception:
            detail = str(exc)
        raise DemoCliError(f"DEMO API returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise DemoCliError(f"DEMO API unavailable: {exc}") from exc
    if not isinstance(payload, dict):
        raise DemoCliError("DEMO API returned a non-object response")
    if payload.get("mode") != "demo" or payload.get("tenant_id") != "DEMO":
        raise DemoCliError("DEMO API response failed tenant/mode verification")
    return payload


def list_scenarios() -> dict[str, Any]:
    return _request("/api/v1/demo/scenarios", token_name="DEMO_READ_TOKEN")


def trigger_scenario(scenario: str) -> dict[str, Any]:
    return _request(
        "/api/v1/demo/scenarios/" + urllib.parse.quote(scenario, safe="") + "/run",
        token_name="DEMO_OPERATOR_TOKEN",
        method="POST",
    )


def get_run(run_id: str) -> dict[str, Any]:
    return _request(
        "/api/v1/demo/runs/" + urllib.parse.quote(run_id, safe=""),
        token_name="DEMO_READ_TOKEN",
    )


def reset_demo() -> dict[str, Any]:
    return _request("/api/v1/demo/reset", token_name="DEMO_RESET_TOKEN", method="POST")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Trigger safe synthetic scenarios through the Chain2Wire DEMO Redpanda/PostgreSQL/S3 pipeline."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scenarios", help="list available examiner scenarios")
    run = commands.add_parser("run", help="publish one scenario to the DEMO tenant")
    run.add_argument("scenario")
    status = commands.add_parser("status", help="show the live processing status and stage events")
    status.add_argument("run_id")
    commands.add_parser("reset", help="reset only the DEMO tenant; requires the separate reset token")
    args = parser.parse_args(argv)

    try:
        if args.command == "scenarios":
            result = list_scenarios()
        elif args.command == "run":
            result = trigger_scenario(args.scenario)
        elif args.command == "status":
            result = get_run(args.run_id)
        else:
            result = reset_demo()
        print(json.dumps(result, indent=2, sort_keys=True, default=str))
        return 0
    except DemoCliError as exc:
        print(f"DEMO CLI error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
