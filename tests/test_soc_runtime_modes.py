from __future__ import annotations

import pytest

from services.soc.runtime import SocMode, SocModeSettings
from services.soc.postgres_store import PostgresSocStore


def _mode_env(prefix: str) -> dict[str, str]:
    return {
        "SOC_MODE": prefix.lower(),
        f"{prefix}_DATABASE_URL": f"postgresql://{prefix.lower()}_app:password@db.internal:5432/{prefix.lower()}?sslmode=verify-full&sslrootcert=%2Fetc%2Fssl%2Fca.pem",
        f"{prefix}_DATABASE_SCHEMA": prefix.lower(),
        f"{prefix}_KAFKA_BOOTSTRAP_SERVERS": "redpanda:9092",
        f"{prefix}_KAFKA_TOPIC": f"chain2wire.{prefix.lower()}.events.v1",
        f"{prefix}_KAFKA_DLQ_TOPIC": f"chain2wire.{prefix.lower()}.quarantine.v1",
        f"{prefix}_S3_ENDPOINT_URL": f"https://{prefix.lower()}-objects.example.test",
        f"{prefix}_S3_REGION": "us-east-1",
        f"{prefix}_S3_SERVER_SIDE_ENCRYPTION": "AES256",
        f"{prefix}_S3_ACCESS_KEY_ID": f"{prefix.lower()}-application",
        f"{prefix}_S3_SECRET_ACCESS_KEY": "s" * 48,
        f"{prefix}_RAW_BUCKET": f"chain2wire-{prefix.lower()}-raw",
        f"{prefix}_EVIDENCE_BUCKET": f"chain2wire-{prefix.lower()}-evidence",
        f"{prefix}_MAX_UPLOAD_BYTES": "10485760",
    }


def test_soc_mode_accepts_only_demo_and_live_and_checks_legacy_conflict():
    assert SocMode.from_env({"SOC_MODE": "DEMO"}).tenant_id == "DEMO"
    assert SocMode.from_env({"SOC_MODE": "LIVE"}).tenant_id == "LIVE"
    assert SocMode.from_env({"CHAIN2WIRE_MODE": "LIVE"}).name == "live"

    with pytest.raises(RuntimeError, match="exactly"):
        SocMode.from_env({"SOC_MODE": "staging"})
    with pytest.raises(RuntimeError, match="conflicts"):
        SocMode.from_env({"SOC_MODE": "demo", "CHAIN2WIRE_MODE": "LIVE"})


def test_demo_mode_never_falls_back_to_live_credentials():
    env = _mode_env("DEMO")
    env.update({
        "DEMO_INGEST_TOKEN": "demo-ingest-" + "i" * 48,
        "DEMO_READ_TOKEN": "demo-read-" + "r" * 48,
        "DEMO_OPERATOR_TOKEN": "demo-operator-" + "o" * 48,
        "DEMO_RESET_TOKEN": "demo-reset-" + "x" * 48,
        "LIVE_INGEST_TOKEN": "live-secret-must-not-be-loaded",
        "LIVE_READ_TOKEN": "live-secret-read-must-not-be-loaded",
        "LIVE_S3_SECRET_ACCESS_KEY": "l" * 48,
    })
    settings = SocModeSettings.from_env(environ=env)
    settings.validate(role="api")

    assert settings.mode == "demo"
    assert settings.tenant_id == "DEMO"
    assert settings.ingest_token == env["DEMO_INGEST_TOKEN"]
    assert settings.read_token == env["DEMO_READ_TOKEN"]
    assert settings.database_url == env["DEMO_DATABASE_URL"]
    assert settings.s3_secret_access_key == env["DEMO_S3_SECRET_ACCESS_KEY"]


def test_live_mode_never_loads_demo_operator_secrets_or_topics():
    env = _mode_env("LIVE")
    env.update({
        "LIVE_INGEST_TOKEN": "live-ingest-" + "i" * 48,
        "LIVE_READ_TOKEN": "live-read-" + "r" * 48,
        "DEMO_OPERATOR_TOKEN": "demo-secret-must-not-be-loaded",
        "DEMO_RESET_TOKEN": "demo-reset-secret-must-not-be-loaded",
        "DEMO_S3_SECRET_ACCESS_KEY": "d" * 48,
        "KAFKA_SECURITY_PROTOCOL": "SSL",
    })
    settings = SocModeSettings.from_env(environ=env)
    settings.validate(role="api")

    assert settings.mode == "live"
    assert settings.tenant_id == "LIVE"
    assert settings.kafka_topic.startswith("chain2wire.live.")
    assert settings.demo_operator_token == ""
    assert settings.demo_reset_token == ""
    assert settings.s3_secret_access_key == env["LIVE_S3_SECRET_ACCESS_KEY"]


def test_demo_api_fails_closed_when_scoped_tokens_are_missing_or_reused():
    env = _mode_env("DEMO")
    env.update({
        "DEMO_INGEST_TOKEN": "a" * 48,
        "DEMO_READ_TOKEN": "a" * 48,
        "DEMO_OPERATOR_TOKEN": "c" * 48,
        "DEMO_RESET_TOKEN": "d" * 48,
    })
    with pytest.raises(RuntimeError, match="must be distinct"):
        SocModeSettings.from_env(environ=env).validate(role="api")


def test_demo_reset_and_run_state_are_refused_by_live_repository():
    repo = PostgresSocStore(
        "postgresql://unused:unused@localhost/soc",
        tenant="LIVE",
        schema="live",
        pool=object(),
    )
    with pytest.raises(PermissionError, match="DEMO tenant"):
        repo.reset_demo_state()
    with pytest.raises(PermissionError, match="not available in LIVE"):
        repo.get_demo_epoch()
    with pytest.raises(PermissionError, match="disabled outside DEMO"):
        repo.create_demo_run("id", "scenario", "key", epoch=1)



def test_remote_postgres_requires_verified_tls_for_api_worker_and_migration():
    env = _mode_env("LIVE")
    env.update({
        "LIVE_INGEST_TOKEN": "live-ingest-" + "i" * 48,
        "LIVE_READ_TOKEN": "live-read-" + "r" * 48,
        "KAFKA_SECURITY_PROTOCOL": "SSL",
    })
    env["LIVE_DATABASE_URL"] = "postgresql://live_app:password@db.example.test:5432/live"
    settings = SocModeSettings.from_env(environ=env)
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        settings.validate(role="api")
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        settings.validate(role="migrate")
    env["LIVE_DATABASE_URL"] += "?sslmode=require"
    settings = SocModeSettings.from_env(environ=env)
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        settings.validate(role="worker")
    env["LIVE_DATABASE_URL"] = (
        "postgresql://live_app:password@db.example.test:5432/live"
        "?sslmode=verify-full&sslrootcert=%2Fetc%2Fssl%2Fca.pem"
    )
    settings = SocModeSettings.from_env(environ=env)
    settings.validate(role="api")
    settings.validate(role="worker")
    settings.validate(role="migrate")


def test_mode_local_compose_postgres_host_is_allowed_but_cross_mode_host_is_not():
    env = _mode_env("DEMO")
    env.update({
        "DEMO_INGEST_TOKEN": "demo-ingest-" + "i" * 48,
        "DEMO_READ_TOKEN": "demo-read-" + "r" * 48,
        "DEMO_OPERATOR_TOKEN": "demo-operator-" + "o" * 48,
        "DEMO_RESET_TOKEN": "demo-reset-" + "x" * 48,
    })
    env["DEMO_DATABASE_URL"] = "postgresql://demo_app:password@demo-postgres:5432/demo"
    SocModeSettings.from_env(environ=env).validate(role="api")
    env["DEMO_DATABASE_URL"] = "postgresql://demo_app:password@live-postgres:5432/live"
    with pytest.raises(RuntimeError, match="sslmode=verify-full"):
        SocModeSettings.from_env(environ=env).validate(role="api")


def test_mode_settings_ignore_generic_soc_and_opposite_mode_infrastructure_fallbacks():
    demo_env = {
        "SOC_MODE": "demo",
        "SOC_DATABASE_URL": "postgresql://wrong-live-host/live",
        "SOC_KAFKA_BOOTSTRAP_SERVERS": "wrong-live-broker:9092",
        "SOC_S3_ENDPOINT_URL": "https://wrong-live-objects.example.test",
        "SOC_INGEST_TOKEN": "wrong-live-ingest-token",
        "LIVE_DATABASE_URL": "postgresql://live-host/live",
        "LIVE_KAFKA_BOOTSTRAP_SERVERS": "live-broker:9092",
        "LIVE_S3_ENDPOINT_URL": "https://live-objects.example.test",
        "LIVE_S3_SECRET_ACCESS_KEY": "l" * 48,
        "LIVE_S3_ACCESS_KEY_ID": "live-access",
        "LIVE_RAW_BUCKET": "live-raw",
        "LIVE_EVIDENCE_BUCKET": "live-evidence",
    }
    settings = SocModeSettings.from_env(environ=demo_env)
    assert settings.database_url == ""
    assert settings.kafka_bootstrap_servers == ""
    assert settings.s3_endpoint_url == ""
    assert settings.ingest_token == ""
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        settings.validate(role="api")


def test_live_mode_ignores_generic_soc_database_and_demo_secrets():
    env = {
        "SOC_MODE": "live",
        "SOC_DATABASE_URL": "postgresql://shared-db/shared",
        "SOC_INGEST_TOKEN": "shared-token",
        "DEMO_DATABASE_URL": "postgresql://demo-db/demo",
        "DEMO_OPERATOR_TOKEN": "d" * 48,
        "DEMO_RESET_TOKEN": "r" * 48,
    }
    settings = SocModeSettings.from_env(environ=env)
    assert settings.database_url == ""
    assert settings.ingest_token == ""
    assert settings.demo_operator_token == ""
    assert settings.demo_reset_token == ""
