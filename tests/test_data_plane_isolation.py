from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _overlay(mode: str) -> dict:
    return yaml.safe_load((ROOT / f"compose.{mode}.yaml").read_text(encoding="utf-8"))


def test_demo_dashboard_cannot_join_the_private_data_plane():
    overlay = _overlay("demo")
    services = overlay["services"]
    api = services["demo-api"]
    dashboard = services["demo-dashboard"]

    assert api["networks"] == [
        "demo_private",
        "demo_dashboard_private",
        "demo_host_access",
    ]
    assert dashboard["networks"] == [
        "demo_dashboard_private",
        "demo_host_access",
    ]
    assert overlay["networks"]["demo_private"]["internal"] is True
    assert overlay["networks"]["demo_dashboard_private"]["internal"] is True
    assert overlay["networks"]["demo_host_access"]["driver"] == "bridge"
    assert "LIVE_S3_SECRET_ACCESS_KEY" not in dashboard["environment"]
    assert "DEMO_S3_SECRET_ACCESS_KEY" not in dashboard["environment"]


def test_live_dashboard_and_api_keep_the_same_frontend_data_plane_split():
    overlay = _overlay("live")
    services = overlay["services"]
    api = services["live-api"]
    dashboard = services["live-dashboard"]

    assert api["networks"] == [
        "live_private",
        "live_dashboard_private",
        "live_host_access",
    ]
    assert dashboard["networks"] == [
        "live_dashboard_private",
        "live_host_access",
    ]
    assert overlay["networks"]["live_private"]["internal"] is True
    assert overlay["networks"]["live_dashboard_private"]["internal"] is True


def test_live_object_archive_helper_is_opt_in_private_and_separate_from_runtime_planes():
    overlay = _overlay("live")
    archive = overlay["services"]["live-object-archive"]

    assert archive["profiles"] == ["object-backup"]
    assert overlay["services"]["live-api"]["build"]["dockerfile"] == "services/ingestion/Dockerfile"
    assert overlay["services"]["live-worker"]["build"]["dockerfile"] == "services/ingestion/Dockerfile"
    assert overlay["services"]["live-migrate"]["build"]["dockerfile"] == "services/ingestion/Dockerfile"
    assert archive["build"]["dockerfile"] == "services/live/object-archive.Dockerfile"
    archive_dockerfile = (ROOT / archive["build"]["dockerfile"]).read_text(encoding="utf-8")
    assert "apt-get install --no-install-recommends -y age" in archive_dockerfile
    assert archive["networks"] == ["live_private"]
    assert "ports" not in archive
    assert archive["read_only"] is True
    assert archive["cap_drop"] == ["ALL"]
    assert archive["security_opt"] == ["no-new-privileges:true"]
    assert archive["tmpfs"] == ["/tmp:size=96m,nosuid,nodev"]
    assert archive["depends_on"]["live-minio"]["condition"] == "service_started"
    assert archive["depends_on"]["live-storage-init"]["condition"] == "service_completed_successfully"
    assert archive["environment"]["SOC_MODE"] == "live"
    assert archive["environment"]["CHAIN2WIRE_MODE"] == "LIVE"
    assert "LIVE_DATABASE_URL" not in archive["environment"]
    assert "LIVE_KAFKA_BOOTSTRAP_SERVERS" not in archive["environment"]
    assert "SOC_JWT_SIGNING_KEYS" not in archive["environment"]


def test_s3_policy_json_only_grants_mode_scoped_object_prefixes():
    demo = json.loads((ROOT / "config/demo-s3-policy.json").read_text(encoding="utf-8"))
    live = json.loads((ROOT / "config/live-s3-policy.json").read_text(encoding="utf-8"))

    demo_resources = [
        resource
        for statement in demo["Statement"]
        for resource in statement.get("Resource", [])
    ]
    live_resources = [
        resource
        for statement in live["Statement"]
        for resource in statement.get("Resource", [])
    ]

    assert any(resource.endswith("/DEMO/*") for resource in demo_resources)
    assert not any("/LIVE/" in resource for resource in demo_resources)
    assert any(resource.endswith("/LIVE/raw/sha256/*") for resource in live_resources)
    assert any(resource.endswith("/LIVE/evidence/sha256/*") for resource in live_resources)
    assert not any("/DEMO/" in resource for resource in live_resources)

    live_object_actions = {
        action
        for statement in live["Statement"]
        for action in statement.get("Action", [])
        if action.startswith("s3:")
    }
    assert "s3:DeleteObject" not in live_object_actions
    assert "s3:DeleteObjectVersion" not in live_object_actions


def test_broker_acl_script_keeps_demo_and_live_api_writes_on_their_own_topics():
    script = (ROOT / "scripts/configure_local_kafka_acls.sh").read_text(encoding="utf-8")
    expected = (
        'acl_topic "CN=chain2wire-live-api" "write,describe" "chain2wire.live.events.v1"',
        'acl_topic "CN=chain2wire-demo-api" "write,describe" "chain2wire.demo.events.v1"',
        'acl_topic "CN=chain2wire-live-worker" "write,describe" "chain2wire.live.quarantine.v1"',
        'acl_topic "CN=chain2wire-demo-worker" "write,describe" "chain2wire.demo.quarantine.v1"',
    )
    for line in expected:
        assert line in script

    forbidden_global_allow = (
        'acl_topic "CN=chain2wire-demo-api" "write,describe" "chain2wire.live.events.v1"',
        'acl_topic "CN=chain2wire-live-api" "write,describe" "chain2wire.demo.events.v1"',
    )
    for line in forbidden_global_allow:
        assert line not in script



def test_live_token_revocation_table_is_scoped_to_runtime_read_insert_delete():
    script = (ROOT / "scripts/create_soc_runtime_role.sh").read_text(encoding="utf-8")
    grant = "GRANT SELECT, INSERT, DELETE ON TABLE public.live_token_revocations TO %I"
    assert grant in script
    assert "GRANT SELECT, INSERT, UPDATE ON TABLE public.live_token_revocations" not in script

def test_runtime_probe_recognises_explicit_silo_permission_denials():
    probe = (ROOT / "eval/verify_data_plane_isolation.py").read_text(encoding="utf-8")
    expected = "Access Denied|AccessDenied|Forbidden|Insufficient permissions|not authorized"
    assert probe.count(expected) == 2
