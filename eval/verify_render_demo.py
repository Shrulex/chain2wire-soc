"""Verify the public Render API is read-only and matches its declared demo-data mode.

Only GET requests and deliberately rejected POST probes are sent. The verifier
never uploads telemetry or writes a valid SOC record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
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


def _request(url: str, *, method: str = "GET", payload: dict[str, Any] | None = None,
             headers: dict[str, str] | None = None,
             timeout: float = 120.0) -> tuple[int, Any, str | None]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request_headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(
        url, data=body, method=method, headers=request_headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw, status = response.read(), response.status
            request_id = response.headers.get("X-Request-ID")
    except urllib.error.HTTPError as exc:
        raw, status = exc.read(), exc.code
        request_id = exc.headers.get("X-Request-ID") if exc.headers else None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"request failed for {url}: {exc.reason}") from exc

    if not raw:
        return status, None, request_id
    try:
        return status, json.loads(raw.decode("utf-8")), request_id
    except (UnicodeDecodeError, json.JSONDecodeError):
        return status, raw.decode("utf-8", errors="replace"), request_id


def _expect_status(name: str, actual: int, expected: int, body: Any) -> None:
    if actual != expected:
        detail = body if isinstance(body, (str, int, float)) else json.dumps(body)
        raise RuntimeError(f"{name}: expected HTTP {expected}, received HTTP {actual}: {detail}")


def verify(
    api_url: str,
    dashboard_url: str,
    timeout: float = 60.0,
    candidate_ui_token: str | None = None,
    api_read_token: str | None = None,
    candidate_inventory_disabled: bool = False,
) -> dict[str, Any]:
    api = _base_url(api_url, "api_url")
    dashboard = _base_url(dashboard_url, "dashboard_url")
    api_read_token = api_read_token or os.getenv("SOC_API_READ_TOKEN")
    report: dict[str, Any] = {
        "verification": "render-read-only-demo",
        "api_url": api,
        "dashboard_url": dashboard,
        "data_mode": "not_checked",
        "checks": [],
        "passed": False,
    }

    def check(name: str, url: str, *, method: str = "GET",
              payload: dict[str, Any] | None = None,
              headers: dict[str, str] | None = None,
              expected: int = 200,
              require_request_id: bool = False) -> Any:
        request_headers = dict(headers or {})
        # Local CI may configure an independent read token on the SOC API.
        # Public Render verification leaves this unset and exercises public read-only mode.
        if url.startswith(api + "/") and api_read_token and "Authorization" not in request_headers:
            request_headers["Authorization"] = f"Bearer {api_read_token}"
        status, body, request_id = _request(
            url, method=method, payload=payload, headers=request_headers, timeout=timeout
        )
        _expect_status(name, status, expected, body)
        check_record: dict[str, Any] = {"name": name, "method": method, "status": status}
        if require_request_id:
            if not isinstance(request_id, str) or not re.fullmatch(r"[0-9a-f]{32}", request_id):
                raise RuntimeError(f"{name}: expected server-generated 32-character hexadecimal X-Request-ID")
            check_record["request_id"] = request_id
        report["checks"].append(check_record)
        return body

    health = check("api_health", f"{api}/healthz", require_request_id=True)
    if not isinstance(health, dict) or health.get("status") != "ok":
        raise RuntimeError("api_health: expected status=ok")
    if health.get("read_only") is not True:
        raise RuntimeError("api_health: read_only is not true")
    demo_mode = health.get("demo_mode")
    seed_summary = health.get("seed_summary")
    if demo_mode is True:
        if (
            not isinstance(seed_summary, dict)
            or seed_summary.get("scenario_count") != 8
            or seed_summary.get("incident_count") != 7
        ):
            raise RuntimeError(
                "api_health: seeded demo must report 8 scenarios and 7 incidents"
            )
        report["data_mode"] = "synthetic_read_only_demo"
    elif demo_mode is False:
        if seed_summary is not None:
            raise RuntimeError(
                "api_health: seed summary should be null when demo mode is disabled"
            )
        report["data_mode"] = "empty_no_synthetic_seed"
    else:
        raise RuntimeError("api_health: demo_mode must be a boolean")

    incidents = check("api_incidents", f"{api}/api/v1/incidents?limit=50", require_request_id=True)
    telemetry = check("api_security_telemetry", f"{api}/api/v1/telemetry/events?limit=50", require_request_id=True)
    drift = check("api_flow_drift", f"{api}/api/v1/telemetry/flow-drift?limit=50", require_request_id=True)
    if demo_mode is True:
        if not isinstance(incidents, list) or len(incidents) != 7:
            raise RuntimeError("api_incidents: expected the 7 seeded synthetic incidents")
        verdicts = {
            row.get("decision", {}).get("final_verdict")
            for row in incidents
            if isinstance(row, dict) and isinstance(row.get("decision"), dict)
        }
        if verdicts != {"NEEDS_HUMAN", "ESCALATE_BLOCK", "DISMISS_FP"}:
            raise RuntimeError("api_incidents: expected all three synthetic triage outcomes")
        if telemetry != []:
            raise RuntimeError("api_security_telemetry: synthetic fixtures must not masquerade as imported telemetry")
        if (
            not isinstance(drift, list)
            or len(drift) != 1
            or drift[0].get("scenario_id") != "m8-benign-no-alert"
        ):
            raise RuntimeError("api_flow_drift: expected one drift-only synthetic observation")
    else:
        for name, value in (("api_incidents", incidents), ("api_security_telemetry", telemetry),
                            ("api_flow_drift", drift)):
            if value != []:
                raise RuntimeError(f"{name}: expected empty store; hosted telemetry is not configured")

    dashboard_health = check("dashboard_health", f"{dashboard}/api/health")
    if not isinstance(dashboard_health, dict) or dashboard_health.get("status") != "ok":
        raise RuntimeError("dashboard_health: invalid health payload")

    # Candidate inventory is intentionally unavailable on the public demo.
    # Local CI may opt in with an isolated test token and verify the full path.
    if candidate_inventory_disabled:
        disabled = check(
            "dashboard_candidate_inventory_disabled",
            f"{dashboard}/api/code-candidates?limit=3",
            expected=503,
        )
        if not isinstance(disabled, dict) or "disabled" not in str(disabled.get("detail", "")).lower():
            raise RuntimeError("dashboard_candidate_inventory_disabled: expected an explicit disabled response")
    elif candidate_ui_token is None:
        unauthorized = check(
            "dashboard_candidate_inventory_requires_token",
            f"{dashboard}/api/code-candidates?limit=3",
            expected=401,
        )
        if not isinstance(unauthorized, dict) or "token" not in str(unauthorized.get("detail", "")).lower():
            raise RuntimeError("dashboard_candidate_inventory_requires_token: missing operator token must be rejected")
    else:
        unauthorized = check(
            "dashboard_candidate_inventory_requires_token",
            f"{dashboard}/api/code-candidates?limit=3",
            expected=401,
        )
        if not isinstance(unauthorized, dict) or "token" not in str(unauthorized.get("detail", "")).lower():
            raise RuntimeError("dashboard_candidate_inventory_requires_token: missing token must be rejected")
        invalid_limit = check(
            "dashboard_candidate_inventory_bounds_limit",
            f"{dashboard}/api/code-candidates?limit=0",
            headers={"Authorization": f"Bearer {candidate_ui_token}"},
            expected=422,
        )
        if not isinstance(invalid_limit, dict) or "limit" not in str(invalid_limit.get("detail", "")).lower():
            raise RuntimeError("dashboard_candidate_inventory_bounds_limit: invalid limit must be rejected")
        candidates = check(
            "dashboard_candidate_inventory_authorized",
            f"{dashboard}/api/code-candidates?limit=100",
            headers={"Authorization": f"Bearer {candidate_ui_token}"},
            expected=200,
            require_request_id=True,
        )
        if (
            not isinstance(candidates, dict)
            or candidates.get("record_type") != "code_static_candidate"
            or candidates.get("candidate_status") != "static_candidate_not_a_verdict"
            or candidates.get("alerts_created") != 0
            or candidates.get("record_count") != 0
            or candidates.get("records") != []
        ):
            raise RuntimeError("dashboard_candidate_inventory_authorized: expected an empty context-only candidate inventory")
    dashboard_incidents = check("dashboard_incidents", f"{dashboard}/api/incidents?limit=50", require_request_id=True)
    dashboard_drift = check("dashboard_flow_drift", f"{dashboard}/api/telemetry/flow-drift?limit=50", require_request_id=True)
    import_disabled = check("dashboard_ingest_disabled", f"{dashboard}/api/ingest/formats", expected=503)
    if not isinstance(import_disabled, dict) or "disabled" not in str(import_disabled.get("detail", "")).lower():
        raise RuntimeError("dashboard_ingest_disabled: hosted upload route must explain that ingestion is disabled")
    if dashboard_incidents != incidents:
        raise RuntimeError("dashboard_incidents: dashboard proxy does not match the SOC API incident feed")
    if dashboard_drift != drift:
        raise RuntimeError("dashboard_flow_drift: dashboard proxy does not match the SOC API drift feed")

    for name, path, heading in (
        ("dashboard_home_page", "/", "Chain2Wire"),
        ("dashboard_provenance_page", "/provenance", "Provenance graph"),
        ("dashboard_code_candidates_page", "/code-candidates", "Code candidates"),
        ("dashboard_verification_page", "/verification", "Verification lab"),
        ("dashboard_telemetry_page", "/telemetry", "Telemetry records"),
        ("dashboard_import_page", "/ingest", "Import telemetry"),
        ("dashboard_manual_page", "/manual", "Operator manual"),
    ):
        page = check(name, f"{dashboard}{path}")
        if not isinstance(page, str) or heading.lower() not in page.lower():
            raise RuntimeError(f"{name}: expected rendered heading/content {heading!r}")

    # Backend API probes and dashboard API routes must return an opaque request ID.
    # The read-only triage route mints one locally and never calls the SOC API.
    for name, url, payload, backend_proxy in (
        ("api_record_write_blocked", f"{api}/api/v1/records",
         {"record_type": "code_alert", "payload": {}}, True),
        ("api_correlation_write_blocked", f"{api}/api/v1/incidents/correlate",
         {"scenario_id": "readonly-verification-probe"}, True),
        ("api_triage_write_blocked", f"{api}/api/v1/incidents/readonly-probe/triage", {}, True),
        ("dashboard_triage_write_blocked", f"{dashboard}/api/incidents/readonly-probe/triage", {}, True),
    ):
        check(
            name, url, method="POST", payload=payload, expected=405,
            require_request_id=backend_proxy,
        )

    report["source_revision"] = os.getenv("GITHUB_SHA")
    report["read_only_contract"] = {
        "api_health_read_only": health.get("read_only") is True,
        "ingestion_disabled": isinstance(import_disabled, dict)
            and "disabled" in str(import_disabled.get("detail", "")).lower(),
        "write_probes_rejected": all(
            item["status"] == 405
            for item in report["checks"]
            if item["name"] in {
                "api_record_write_blocked",
                "api_correlation_write_blocked",
                "api_triage_write_blocked",
                "dashboard_triage_write_blocked",
            }
        ),
        "dashboard_proxy_consistent": dashboard_incidents == incidents and dashboard_drift == drift,
        "rendered_dashboard_pages": [
            item["name"] for item in report["checks"]
            if item["name"].startswith("dashboard_") and item["name"].endswith("_page")
        ],
    }
    report["check_count"] = len(report["checks"])
    report["passed"] = True
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify Render's read-only research demo in empty or seeded mode."
    )
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--dashboard-url", required=True)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--candidate-ui-token", default=None, help="Optional local-only UI token for testing the private candidate inventory")
    parser.add_argument("--candidate-inventory-disabled", action="store_true", help="Expect HTTP 503 when candidate access is deliberately unconfigured")
    parser.add_argument(
        "--output", default="artifacts/deployment/render-demo-verification.json"
    )
    args = parser.parse_args()
    try:
        result = verify(
            args.api_url, args.dashboard_url, args.timeout,
            candidate_ui_token=args.candidate_ui_token,
            candidate_inventory_disabled=args.candidate_inventory_disabled,
        )
    except (ValueError, RuntimeError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}, indent=2))
        raise SystemExit(1) from exc
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
    output.write_text(serialized, encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps({
        "passed": True, "check_count": result["check_count"],
        "output": str(output), "sha256": digest, "report": result,
    }, indent=2))


if __name__ == "__main__":
    main()
