from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_local_live_tls_profile_is_loopback_and_uses_internal_ca():
    compose = (ROOT / "compose.live.tls.yaml").read_text(encoding="utf-8")
    caddy = (ROOT / "Caddyfile.live.local").read_text(encoding="utf-8")
    runbook = (ROOT / "docs/live/TLS_REVERSE_PROXY_RUNBOOK.md").read_text(encoding="utf-8")

    assert '127.0.0.1:${LIVE_TLS_PORT:-8443}:8443' in compose
    assert 'profiles: ["live-tls"]' in compose
    assert "tls internal" in caddy
    assert "reverse_proxy live-dashboard:3000" in caddy
    assert "reverse_proxy live-api:8010" in caddy
    assert 'X-Content-Type-Options "nosniff"' in caddy
    assert 'X-Frame-Options "DENY"' in caddy
    assert "production certificate" in runbook
    assert "local-only" in runbook
    assert "operator-owned DNS names" in runbook


def test_tls_smoke_topology_uses_same_caddyfile_and_isolated_upstreams():
    compose = (ROOT / "compose.live.tls.smoke.yaml").read_text(encoding="utf-8")
    overlay = (ROOT / "compose.live.tls.yaml").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/live-tls-profile.yml").read_text(encoding="utf-8")

    assert "live-api:" in compose
    assert "live-dashboard:" in compose
    assert "live-caddy:" in overlay
    assert "Caddyfile.live.local:/etc/caddy/Caddyfile:ro" in overlay
    assert "curl --silent --show-error --fail --cacert" in workflow
    assert "--retry-all-errors" in workflow
    assert "CA-validated dashboard/API HTTPS readiness did not converge" in workflow
    assert "live-tls-reverse-proxy-acceptance" in workflow
