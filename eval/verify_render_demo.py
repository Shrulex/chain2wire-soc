"""Verify the hosted, read-only Render research demo using safe HTTP checks.

The verifier performs only GETs plus POST probes that are expected to return
HTTP 405. It never sends a valid write operation or real evidence payload.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit


def _base_url(value: str, name: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError(f"{name} must be an absolute http(s) URL")
    if parts.username or parts.password:
        raise ValueError(f"{name} must not embed credentials")
    if parts.query or parts.fragment:
        raise ValueError(f"{name} must not include a query string or fragment")
    return value.rstrip("/")


def _request(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 120.0,
) -> tuple[int, Any]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
    except urllib.error.URLError as exc:
        raise RuntimeError(f"request failed for {url}: {exc.reason}") from exc

    if not raw:
        return status, None
    try:
        return status, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return status, raw.decode("utf-8", errors="replace")


def _expect_status(name: str, status: int, expected: int, body: Any) -> None:
    if status != expected:
        detail = body if isinstance(body, (str, int, float)) else json.dumps(body)
        raise RuntimeError(
            f"{name}: expected HTTP {expected}, received HTTP {status}: {detail}"
        )


def verify(api_url: str, dashboard_url: str, timeout: float = 60.0) -> dict[str, Any]:
    api = _base_url(api_url, "api_url")
    dashboard = _base_url(dashboard_url, "dashboard_url")
    report: dict[str, Any] = {
        "verification": "render-read-only-demo",
        "api_url": api,
        "dashboard_url": dashboard,
        "checks": [],
        "passed": False,
    }

    def check(name: str, url: str, *, method: str = "GET",
              payload: dict[str, Any] | None = None, expected: int = 200) -> Any:
        status, body = _request(
            url, method=method, payload=payload, timeout=timeout
        )
        _expect_status(name, status, expected, body)
        report["checks"].append({"name": name, "method": method, "status": status})
        return body

    api_health = check("api_health", f"{api}/healthz")
    if not isinstance(api_health, dict):
        raise RuntimeError("api_health: response was not a JSON object")
    if api_health.get("status") != "ok":
        raise RuntimeError("api_health: status was not 'ok'")
    if api_health.get("read_only") is not True:
        raise RuntimeError("api_health: read_only is not true")
    if api_health.get("demo_mode") is not True:
        raise RuntimeError("api_health: demo_mode is not true")
    seed = api_health.get("seed_summary") or {}
    if seed.get("scenario_count") != 8 or seed.get("incident_count") != 7:
        raise RuntimeError("api_health: expected 8 seeded scenarios and 7 incidents")

    incidents = check("api_incidents", f"{api}/api/v1/incidents?limit=50")
    if not isinstance(incidents, list) or len(incidents) != 7:
        raise RuntimeError("api_incidents: expected exactly 7 seeded incidents")
    verdicts = {
        (item.get("decision") or {}).get("final_verdict")
        for item in incidents
        if isinstance(item, dict)
    }
    required_verdicts = {"ESCALATE_BLOCK", "NEEDS_HUMAN", "DISMISS_FP"}
    if not required_verdicts.issubset(verdicts):
        raise RuntimeError("api_incidents: expected all three demonstration dispositions")

    incident_id = incidents[0].get("incident_id")
    if not isinstance(incident_id, str) or not incident_id:
        raise RuntimeError("api_incidents: first row did not include incident_id")

    check("api_incident_detail", f"{api}/api/v1/incidents/{incident_id}")
    sarif = check("api_sarif", f"{api}/api/v1/incidents/{incident_id}/sarif")
    if not isinstance(sarif, dict) or sarif.get("version") != "2.1.0":
        raise RuntimeError("api_sarif: expected SARIF version 2.1.0")

    drift = check("api_flow_drift_telemetry", f"{api}/api/v1/telemetry/flow-drift?limit=50")
    if not isinstance(drift, list):
        raise RuntimeError("api_flow_drift_telemetry: expected a JSON list")

    if (
        len(drift) != 1
        or drift[0].get("record_type") != "flow_drift_observation"
        or drift[0].get("scenario_id") != "m8-benign-no-alert"
        or drift[0].get("details", {}).get("interpretation")
        != "distribution change only; not an attack verdict"
    ):
        raise RuntimeError("api_flow_drift_telemetry: expected standalone drift context")

    dashboard_health = check("dashboard_health", f"{dashboard}/api/health")
    if not isinstance(dashboard_health, dict) or dashboard_health.get("status") != "ok":
        raise RuntimeError("dashboard_health: dashboard health payload is invalid")
    dashboard_incidents = check(
        "dashboard_incidents", f"{dashboard}/api/incidents?limit=50"
    )
    if not isinstance(dashboard_incidents, list) or len(dashboard_incidents) != 7:
        raise RuntimeError("dashboard_incidents: expected exactly 7 incidents")
    check(
        "dashboard_incident_detail",
        f"{dashboard}/api/incidents/{incident_id}",
    )

    dashboard_drift = check(
        "dashboard_flow_drift_telemetry",
        f"{dashboard}/api/telemetry/flow-drift?limit=50",
    )
    for name, path, heading in (
        ("dashboard_provenance_page", "/provenance", "Provenance graph"),
        ("dashboard_verification_page", "/verification", "Verification lab"),
        ("dashboard_telemetry_page", "/telemetry", "Model telemetry"),
    ):
        page = check(name, f"{dashboard}{path}")
        if not isinstance(page, str) or heading not in page:
            raise RuntimeError(f"{name}: expected rendered page heading {heading!r}")

    if not isinstance(dashboard_drift, list):
        raise RuntimeError("dashboard_flow_drift_telemetry: expected a JSON list")

    if (
        len(dashboard_drift) != 1
        or dashboard_drift[0].get("record_type") != "flow_drift_observation"
    ):
        raise RuntimeError("dashboard_flow_drift_telemetry: expected standalone drift context")

    # Read-only boundary probes: every mutation must return 405.
    check(
        "api_record_write_blocked",
        f"{api}/api/v1/records",
        method="POST",
        payload={"record_type": "code_alert", "payload": {}},
        expected=405,
    )
    check(
        "api_correlation_write_blocked",
        f"{api}/api/v1/incidents/correlate",
        method="POST",
        payload={"scenario_id": "read-only-verification-probe"},
        expected=405,
    )
    check(
        "api_triage_write_blocked",
        f"{api}/api/v1/incidents/{incident_id}/triage",
        method="POST",
        payload={},
        expected=405,
    )
    check(
        "dashboard_triage_write_blocked",
        f"{dashboard}/api/incidents/{incident_id}/triage",
        method="POST",
        payload={},
        expected=405,
    )

    report["seed"] = {
        "scenarios": seed["scenario_count"],
        "incidents": seed["incident_count"],
    }
    report["dispositions"] = sorted(verdicts)
    report["check_count"] = len(report["checks"])
    report["passed"] = True
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify Render's public read-only synthetic research demo."
    )
    parser.add_argument("--api-url", required=True, help="API base URL, e.g. https://api.onrender.com")
    parser.add_argument("--dashboard-url", required=True, help="Dashboard base URL, e.g. https://demo.onrender.com")
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="Per-request timeout in seconds; use a larger value for free-tier cold starts.",
    )
    parser.add_argument(
        "--output",
        default="artifacts/deployment/render-demo-verification.json",
        help="Path for the verification JSON evidence report.",
    )
    args = parser.parse_args()
    try:
        result = verify(args.api_url, args.dashboard_url, args.timeout)
    except (ValueError, RuntimeError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, indent=2))
        raise SystemExit(1) from exc
    serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(serialized, encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps({
        "passed": True,
        "check_count": result["check_count"],
        "output": str(output),
        "sha256": digest,
        "report": result,
    }, indent=2))


if __name__ == "__main__":
    main()
