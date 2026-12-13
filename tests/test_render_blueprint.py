from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_render_blueprint_contains_only_two_free_services_and_no_paid_stateful_resources():
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    services = blueprint["services"]

    assert {service["name"] for service in services} == {
        "chain2wire-soc-api",
        "chain2wire-soc-dashboard",
    }
    assert all(service["type"] == "web" for service in services)
    assert all(service["plan"] == "free" for service in services)
    assert all(service["region"] == "singapore" for service in services)
    assert all(service["autoDeployTrigger"] == "checksPass" for service in services)
    assert "databases" not in blueprint
    assert "envVarGroups" not in blueprint


def test_render_blueprint_uses_api_external_url_for_free_dashboard_service():
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    dashboard = next(
        item for item in blueprint["services"]
        if item["name"] == "chain2wire-soc-dashboard"
    )
    api_url = next(item for item in dashboard["envVars"] if item["key"] == "SOC_API_BASE_URL")

    assert api_url["fromService"] == {
        "type": "web",
        "name": "chain2wire-soc-api",
        "envVarKey": "RENDER_EXTERNAL_URL",
    }
    assert dashboard["healthCheckPath"] == "/api/health"
    assert "npm install --include=dev" in dashboard["buildCommand"]


def test_render_soc_api_seeds_synthetic_demo_read_only_with_ephemeral_sqlite():
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    api = next(
        item for item in blueprint["services"]
        if item["name"] == "chain2wire-soc-api"
    )
    env = {item["key"]: item.get("value") for item in api["envVars"]}

    assert env["SOC_READ_ONLY"] == "true"
    assert env["SOC_DEMO_MODE"] == "true"
    assert env["SOC_DATABASE_PATH"] == "/tmp/chain2wire-soc.sqlite3"
    assert api["healthCheckPath"] == "/healthz"


def test_render_blueprint_does_not_configure_secrets_or_dataset_acquisition():
    text = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "sync: false" not in text
    assert "generateValue" not in text
    assert "DATABASE_URL" not in text
    assert "ANTHROPIC_API_KEY" not in text


def test_full_stack_ci_smoke_uses_the_same_empty_non_seeded_api_mode():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert 'SOC_READ_ONLY: "true"' in workflow
    assert 'SOC_MODE: "demo"' in workflow
    assert 'SOC_DEMO_MODE: "false"' in workflow
    assert "d['demo_mode'] is True and d['seed_summary'] is None" in workflow
