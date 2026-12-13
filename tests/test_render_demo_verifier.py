import io
import json
import urllib.error
from unittest.mock import patch

import pytest

from eval.verify_render_demo import verify


class _Response:
    def __init__(self, payload, status=200, headers=None):
        self.payload = payload
        self.status = status
        self.headers = headers if headers is not None else {"X-Request-ID": "a" * 32}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_hosted_verifier_checks_empty_data_and_blocks_all_mutations():
    def fake_urlopen(request, timeout):
        assert timeout == 12
        url = request.full_url
        if request.get_method() == "POST":
            raise urllib.error.HTTPError(url, 405, "Method Not Allowed", {"X-Request-ID": "b" * 32}, None)
        if url.endswith("/healthz"):
            return _Response({
                "status": "ok", "read_only": True, "demo_mode": False,
                "seed_summary": None,
            })
        if url.endswith("/api/health"):
            return _Response({"status": "ok", "mode": "read-only-research-demo"})
        if url.endswith("/api/v1/incidents?limit=50"):
            return _Response([])
        if url.endswith("/api/v1/telemetry/events?limit=50"):
            return _Response([])
        if url.endswith("/api/v1/telemetry/flow-drift?limit=50"):
            return _Response([])
        if url.endswith("/api/incidents?limit=50"):
            return _Response([])
        if url.endswith("/api/telemetry/flow-drift?limit=50"):
            return _Response([])
        if url.endswith("/api/ingest/formats"):
            raise urllib.error.HTTPError(
                url, 503, "Service Unavailable", {"X-Request-ID": "c" * 32},
                io.BytesIO(b'{"detail":"Telemetry import is disabled in this hosted read-only deployment."}'),
            )
        if url.endswith("/api/code-candidates?limit=3"):
            raise urllib.error.HTTPError(
                url, 503, "Service Unavailable", {},
                io.BytesIO(b'{"detail":"Private code-candidate inventory is disabled in this dashboard environment."}'),
            )
        if url.endswith("/"):
            return _Response("<html><h1>Chain2Wire</h1></html>")
        if url.endswith("/provenance"):
            return _Response("<html><h1>Provenance graph</h1></html>")
        if url.endswith("/verification"):
            return _Response("<html><h1>Verification lab</h1></html>")
        if url.endswith("/telemetry"):
            return _Response("<html><h1>Telemetry records</h1></html>")
        if url.endswith("/ingest"):
            return _Response("<html><h1>Import telemetry</h1></html>")
        if url.endswith("/manual"):
            return _Response("<html><h1>Operator manual</h1></html>")
        if url.endswith("/code-candidates"):
            return _Response("<html><h1>Code candidates</h1></html>")
        return _Response({"detail": "not found"})

    with patch("urllib.request.urlopen", side_effect=fake_urlopen) as mocked:
        report = verify(
            "https://api.example.test",
            "https://dashboard.example.test",
            timeout=12,
            candidate_inventory_disabled=True,
        )

    assert report["passed"] is True
    assert report["data_mode"] == "empty_no_synthetic_seed"
    assert report["check_count"] == 20
    assert [
        {key: value for key, value in check.items() if key != "request_id"}
        for check in report["checks"][-4:]
    ] == [
        {"name": "api_record_write_blocked", "method": "POST", "status": 405},
        {"name": "api_correlation_write_blocked", "method": "POST", "status": 405},
        {"name": "api_triage_write_blocked", "method": "POST", "status": 405},
        {"name": "dashboard_triage_write_blocked", "method": "POST", "status": 405},
    ]
    checks_with_ids = [check for check in report["checks"] if "request_id" in check]
    assert len(checks_with_ids) == 10
    assert all(
        len(check["request_id"]) == 32
        and all(character in "0123456789abcdef" for character in check["request_id"])
        for check in checks_with_ids
    )
    assert mocked.call_count == 20


def test_hosted_verifier_rejects_inconsistent_seed_summary():
    def fake_urlopen(request, timeout):
        return _Response({
            "status": "ok", "read_only": True, "demo_mode": False,
            "seed_summary": {"scenario_count": 8, "incident_count": 7},
        })

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        with pytest.raises(RuntimeError, match="seed summary should be null"):
            verify("https://api.example.test", "https://dashboard.example.test")


def test_hosted_verifier_accepts_seeded_read_only_demo():
    incident_rows = [
        {"incident_id": f"synthetic-{index}", "decision": {"final_verdict": verdict}}
        for index, verdict in enumerate([
            "NEEDS_HUMAN", "NEEDS_HUMAN", "NEEDS_HUMAN", "NEEDS_HUMAN",
            "ESCALATE_BLOCK", "DISMISS_FP", "NEEDS_HUMAN",
        ])
    ]
    drift_rows = [{"scenario_id": "m8-benign-no-alert"}]

    def fake_urlopen(request, timeout):
        url = request.full_url
        if request.get_method() == "POST":
            raise urllib.error.HTTPError(url, 405, "Method Not Allowed", {"X-Request-ID": "b" * 32}, None)
        if url.endswith("/healthz"):
            return _Response({
                "status": "ok", "read_only": True, "demo_mode": True,
                "seed_summary": {"scenario_count": 8, "incident_count": 7},
            })
        if url.endswith("/api/health"):
            return _Response({"status": "ok", "mode": "read-only-research-demo"})
        if url.endswith("/api/v1/incidents?limit=50") or url.endswith("/api/incidents?limit=50"):
            return _Response(incident_rows)
        if url.endswith("/api/v1/telemetry/events?limit=50"):
            return _Response([])
        if url.endswith("/api/v1/telemetry/flow-drift?limit=50") or url.endswith("/api/telemetry/flow-drift?limit=50"):
            return _Response(drift_rows)
        if url.endswith("/api/ingest/formats"):
            raise urllib.error.HTTPError(
                url, 503, "Service Unavailable", {"X-Request-ID": "c" * 32},
                io.BytesIO(b'{"detail":"Telemetry import is disabled in this hosted read-only deployment."}'),
            )
        if url.endswith("/api/code-candidates?limit=3"):
            raise urllib.error.HTTPError(
                url, 401, "Unauthorized", {},
                io.BytesIO(b'{"detail":"Valid local dashboard operator token required."}'),
            )
        for page, heading in (
            ("/", "Chain2Wire"), ("/provenance", "Provenance graph"),
            ("/verification", "Verification lab"), ("/telemetry", "Telemetry records"),
            ("/ingest", "Import telemetry"), ("/code-candidates", "Code candidates"),
            ("/manual", "Operator manual"),
        ):
            if url.endswith(page):
                return _Response(f"<html><h1>{heading}</h1></html>")
        return _Response({"detail": "not found"})

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        report = verify(
            "https://api.example.test",
            "https://dashboard.example.test",
            timeout=12,
        )

    assert report["passed"] is True
    assert report["data_mode"] == "synthetic_read_only_demo"
    assert report["check_count"] == 20
    assert report["checks"][1]["name"] == "api_incidents"


def test_hosted_verifier_rejects_credentials_in_base_url():
    with pytest.raises(ValueError, match="must not embed credentials"):
        verify("https://user:password@api.example.test", "https://dashboard.example.test")


def test_verifier_cli_writes_newline_terminated_json_and_sha256(
    tmp_path, monkeypatch, capsys
):
    from eval import verify_render_demo

    output = tmp_path / "evidence" / "render-check.json"
    calls = {}

    def fake_verify(api_url, dashboard_url, timeout, candidate_ui_token=None, candidate_inventory_disabled=False):
        calls.update({
            "api_url": api_url,
            "dashboard_url": dashboard_url,
            "timeout": timeout,
        })
        return {"passed": True, "check_count": 17}

    monkeypatch.setattr(verify_render_demo, "verify", fake_verify)
    monkeypatch.setattr(
        "sys.argv",
        [
            "verify_render_demo",
            "--api-url", "https://api.example.test",
            "--dashboard-url", "https://dashboard.example.test",
            "--output", str(output),
        ],
    )

    verify_render_demo.main()

    raw = output.read_bytes()
    assert raw.endswith(b"\n")
    assert json.loads(raw)["passed"] is True
    assert calls["timeout"] == 120.0
    printed = json.loads(capsys.readouterr().out)
    assert printed["passed"] is True
    assert printed["sha256"] == __import__("hashlib").sha256(raw).hexdigest()


@pytest.mark.parametrize("headers", [
    {},
    {"X-Request-ID": "caller-supplied-not-hex"},
    {"X-Request-ID": "a" * 31},
    {"X-Request-ID": "g" * 32},
])
def test_hosted_verifier_rejects_missing_or_malformed_request_ids(headers):
    def fake_urlopen(request, timeout):
        return _Response({
            "status": "ok", "read_only": True, "demo_mode": False,
            "seed_summary": None,
        }, headers=headers)

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        with pytest.raises(RuntimeError, match="server-generated 32-character hexadecimal X-Request-ID"):
            verify("https://api.example.test", "https://dashboard.example.test")

def test_render_dashboard_triage_blocker_mints_request_id_without_proxying():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    route = (
        root
        / "dashboard"
        / "app"
        / "api"
        / "incidents"
        / "[incidentId]"
        / "triage"
        / "route.ts"
    ).read_text(encoding="utf-8")
    assert 'import { randomUUID } from "node:crypto"' in route
    assert 'const requestId = randomUUID().replace(/-/g, "")' in route
    assert '"X-Request-ID": requestId' in route
    assert "proxySoc" not in route
    assert "405" in route
