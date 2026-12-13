from __future__ import annotations

import json
import re
import stat

from eval.create_compose_smoke_env import create
from eval.verify_compose_runtime import make_ci_jwt, read_dotenv
from shared.jwt_rbac import load_jwt_keys, verify_soc_jwt


def test_compose_env_generator_replaces_placeholders_and_links_demo_database_credentials(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.demo.example").write_text(
        "\n".join([
            "NEO4J_PASSWORD=unused-demo-placeholder",
            "EVENT_DATABASE_ENCRYPTION_KEY=" + "0" * 64,
            "SOC_DATABASE_ENCRYPTION_KEY=" + "1" * 64,
            "SOC_API_TOKEN=replace_with_secret",
            "SOC_API_READ_TOKEN=replace_with_other_secret",
            "DEMO_POSTGRES_DB=chain2wire_demo",
            "DEMO_POSTGRES_RUNTIME_USER=chain2wire_demo_app",
            "DEMO_POSTGRES_RUNTIME_PASSWORD=replace_with_runtime_password",
            "DEMO_DATABASE_URL=postgresql://chain2wire_demo_app:replace_with_runtime_password@demo-postgres:5432/chain2wire_demo",
            "KAFKA_CERT_GID=1000",
        ]) + "\n",
        encoding="utf-8",
    )

    generated = create("demo")
    values = read_dotenv(str(generated))

    assert stat.S_IMODE(generated.stat().st_mode) == 0o600
    assert values["NEO4J_PASSWORD"] != "unused-demo-placeholder"
    assert values["EVENT_DATABASE_ENCRYPTION_KEY"] != "0" * 64
    assert values["SOC_DATABASE_ENCRYPTION_KEY"] != "1" * 64
    assert values["SOC_API_TOKEN"] != values["SOC_API_READ_TOKEN"]
    assert values["DEMO_DATABASE_URL"] == (
        "postgresql://chain2wire_demo_app:"
        + values["DEMO_POSTGRES_RUNTIME_PASSWORD"]
        + "@demo-postgres:5432/chain2wire_demo"
    )
    assert values["KAFKA_CERT_GID"].isdigit()
    assert not any("replace_with_" in value or value.startswith("unused-") for value in values.values())


def test_compose_live_smoke_jwt_is_valid_for_only_the_requested_live_role(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.live.example").write_text(
        "\n".join([
            "SOC_JWT_SIGNING_KEYS=" + json.dumps({"live-k1": "replace_with_signing_secret"}),
            "SOC_JWT_ISSUER=https://identity.example.com/",
            "SOC_JWT_AUDIENCE=chain2wire-live",
            "KAFKA_CERT_GID=1000",
        ]) + "\n",
        encoding="utf-8",
    )
    generated = create("live")
    settings = read_dotenv(str(generated))
    token = make_ci_jwt("Ingestor", settings)

    principal = verify_soc_jwt(
        token,
        tenant_id="LIVE",
        issuer=settings["SOC_JWT_ISSUER"],
        audience=settings["SOC_JWT_AUDIENCE"],
        allowed_roles=("Admin", "Ingestor"),
        keys=load_jwt_keys(settings),
    )
    assert principal.tenant_id == "LIVE"
    assert principal.role == "Ingestor"
    assert principal.subject == "chain2wire-compose-ci"
