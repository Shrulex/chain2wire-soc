import json
import urllib.error
from unittest.mock import patch

import pytest

from eval.verify_render_demo import verify


class _Response:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_hosted_demo_verifier_checks_read_paths_and_all_mutations_are_blocked():
    incidents = [
        {
            "incident_id": f"incident-{index}",
            "decision": {"final_verdict": verdict},
        }
        for index, verdict in enumerate([
            "ESCALATE_BLOCK",
            "NEEDS_HUMAN",
            "DISMISS_FP",
            "NEEDS_HUMAN",
            "ESCALATE_BLOCK",
            "NEEDS_HUMAN",
            "DISMISS_FP",
        ])
    ]

    def fake_urlopen(request, timeout):
        assert timeout == 12
        url = request.full_url
        if request.get_method() == "POST":
            raise urllib.error.HTTPError(url, 405, "Method Not Allowed", {}, None)
        if url.endswith("/healthz"):
            return _Response({
                "status": "ok",
                "read_only": True,
                "demo_mode": True,
                "seed_summary": {"scenario_count": 8, "incident_count": 7},
            })
        if url.endswith("/api/health"):
            return _Response({"status": "ok", "mode": "read-only-research-demo"})
        if url.endswith("/api/v1/incidents?limit=50") or url.endswith("/api/incidents?limit=50"):
            return _Response(incidents)
        if url.endswith("/sarif"):
            return _Response({"version": "2.1.0", "runs": [{"results": []}]})
        if url.endswith("/api/v1/telemetry/flow-drift?limit=50") or url.endswith("/api/telemetry/flow-drift?limit=50"):
            return _Response([{
                "record_id": "drift-event",
                "scenario_id": "m8-benign-no-alert",
                "record_type": "flow_drift_observation",
                "details": {"interpretation": "distribution change only; not an attack verdict"},
            }])
        if url.endswith("/provenance"):
            return _Response("<html><h1>Provenance graph</h1></html>")
        if url.endswith("/verification"):
            return _Response("<html><h1>Verification lab</h1></html>")
        if url.endswith("/telemetry"):
            return _Response("<html><h1>Model telemetry</h1></html>")
        return _Response({"incident": {"incident_id": "incident-0"}})

    with patch("urllib.request.urlopen", side_effect=fake_urlopen) as mocked:
        report = verify(
            "https://api.example.test",
            "https://dashboard.example.test",
            timeout=12,
        )

    assert report["passed"] is True
    assert report["seed"] == {"scenarios": 8, "incidents": 7}
    assert report["check_count"] == 16
    assert {
        check["name"] for check in report["checks"]
        if check["name"].startswith("dashboard_") and check["name"].endswith("_page")
    } == {
        "dashboard_provenance_page",
        "dashboard_verification_page",
        "dashboard_telemetry_page",
    }
    assert report["checks"][-4:] == [
        {"name": "api_record_write_blocked", "method": "POST", "status": 405},
        {"name": "api_correlation_write_blocked", "method": "POST", "status": 405},
        {"name": "api_triage_write_blocked", "method": "POST", "status": 405},
        {"name": "dashboard_triage_write_blocked", "method": "POST", "status": 405},
    ]
    assert mocked.call_count == 16


def test_hosted_demo_verifier_fails_when_api_is_not_read_only():
    def fake_urlopen(request, timeout):
        return _Response({
            "status": "ok",
            "read_only": False,
            "demo_mode": True,
            "seed_summary": {"scenario_count": 8, "incident_count": 7},
        })

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        with pytest.raises(RuntimeError, match="read_only is not true"):
            verify("https://api.example.test", "https://dashboard.example.test")


def test_hosted_demo_verifier_rejects_credentials_in_base_url():
    with pytest.raises(ValueError, match="must not embed credentials"):
        verify(
            "https://user:password@api.example.test",
            "https://dashboard.example.test",
        )

def test_verifier_cli_writes_newline_terminated_json_and_sha256(
    tmp_path, monkeypatch, capsys
):
    from eval import verify_render_demo

    output = tmp_path / "evidence" / "render-check.json"
    calls = {}

    def fake_verify(api_url, dashboard_url, timeout):
        calls.update({
            "api_url": api_url,
            "dashboard_url": dashboard_url,
            "timeout": timeout,
        })
        return {"passed": True, "check_count": 13}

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

