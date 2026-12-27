from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
COMPOSE_PATH = ROOT / "docker-compose.yml"


def load_compose():
    return yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))


def test_compose_file_parses_and_services_use_opt_in_profiles():
    compose = load_compose()
    services = compose["services"]

    assert set(services) == {
        "redpanda-config-init",
        "redpanda",
        "kafka-acl-init",
        "neo4j",
        "anvil",
        "ingestion-api",
        "soc-api",
        "soc-relay",
        "zeek-sensor",
    }
    for name in ("redpanda-config-init", "redpanda", "kafka-acl-init", "neo4j", "anvil", "ingestion-api", "soc-api", "soc-relay"):
        assert "full-lab" in services[name]["profiles"]
    assert services["redpanda-config-init"]["network_mode"] == "none"
    assert services["redpanda-config-init"]["user"] == "0:0"
    assert services["redpanda-config-init"]["restart"] == "no"
    assert services["redpanda"]["depends_on"]["redpanda-config-init"]["condition"] == "service_completed_successfully"
    assert services["kafka-acl-init"]["network_mode"] == "service:redpanda"
    assert services["kafka-acl-init"]["restart"] == "no"
    assert "zeek-offline" in services["zeek-sensor"]["profiles"]


def test_neo4j_healthcheck_uses_the_configured_password():
    neo4j = load_compose()["services"]["neo4j"]
    environment = neo4j["environment"]
    healthcheck = " ".join(neo4j["healthcheck"]["test"])

    expected_password = "${NEO4J_PASSWORD:?Set NEO4J_PASSWORD in .env}"
    assert environment["NEO4J_AUTH"] == f"neo4j/{expected_password}"
    assert environment["NEO4J_PASSWORD"] == expected_password
    assert "$$NEO4J_PASSWORD" in healthcheck
    assert "$$$" not in healthcheck


def test_ingestion_api_is_loopback_only_and_waits_for_redpanda():
    services = load_compose()["services"]
    ingestion = services["ingestion-api"]

    assert ingestion["ports"] == ["127.0.0.1:8001:8001"]
    assert ingestion["depends_on"]["redpanda"]["condition"] == "service_healthy"
    assert ingestion["environment"]["KAFKA_BOOTSTRAP"] == "redpanda:9092"


def test_zeek_uses_an_explicit_offline_pcap_and_pinned_image():
    zeek = load_compose()["services"]["zeek-sensor"]

    assert zeek["image"] == "zeek/zeek:8.0.12"
    assert "zeek-offline" in zeek["profiles"]
    assert "/pcaps" in zeek["volumes"][0]
    assert "-r" in zeek["command"]
    assert "-i docker0" not in zeek["command"]


def test_compose_does_not_mount_the_host_docker_socket():
    compose_text = COMPOSE_PATH.read_text(encoding="utf-8")
    assert "/var/run/docker.sock" not in compose_text


def test_soc_api_and_relay_are_opt_in_and_loopback_only():
    services = load_compose()["services"]
    soc_api = services["soc-api"]
    relay = services["soc-relay"]

    assert soc_api["profiles"] == ["full-lab"]
    assert soc_api["ports"] == ["127.0.0.1:8002:8002"]
    assert soc_api["environment"]["SOC_DATABASE_PATH"] == "/app/data/soc.sqlite3"
    assert "soc_data:/app/data" in soc_api["volumes"]
    assert soc_api["healthcheck"]["test"][-1].endswith("/healthz', timeout=2)")

    assert relay["profiles"] == ["full-lab"]
    assert "ports" not in relay
    assert relay["environment"]["KAFKA_BOOTSTRAP"] == "redpanda:9092"
    assert relay["environment"]["SOC_API_URL"] == "http://soc-api:8002"
    assert relay["depends_on"]["redpanda"]["condition"] == "service_healthy"
    assert relay["depends_on"]["soc-api"]["condition"] == "service_healthy"


def test_ingestion_and_relay_wait_for_mtls_acl_bootstrap_and_use_tls():
    services = load_compose()["services"]
    for name in ("ingestion-api", "soc-relay"):
        service = services[name]
        assert service["environment"]["KAFKA_SECURITY_PROTOCOL"] == "SSL"
        assert service["environment"]["KAFKA_SSL_CAFILE"].startswith("/etc/chain2wire/kafka/")
        assert service["environment"]["KAFKA_SSL_CERTFILE"].startswith("/etc/chain2wire/kafka/")
        assert service["environment"]["KAFKA_SSL_KEYFILE"].startswith("/etc/chain2wire/kafka/")
        assert service["depends_on"]["kafka-acl-init"]["condition"] == "service_completed_successfully"


def test_redpanda_requires_mtls_and_does_not_publish_admin_api():
    services = load_compose()["services"]
    broker = services["redpanda"]
    assert broker["ports"] == ["127.0.0.1:19092:19092"]
    assert broker["group_add"] == ["${KAFKA_CERT_GID:-1000}"]
    assert "redpanda_config:/etc/redpanda" in broker["volumes"]
    assert "9644" not in " ".join(broker["ports"])



def test_full_lab_refuses_known_fallback_credentials_and_requires_separate_secrets():
    services = load_compose()["services"]
    ingestion_env = services["ingestion-api"]["environment"]
    soc_env = services["soc-api"]["environment"]
    relay_env = services["soc-relay"]["environment"]
    neo4j_env = services["neo4j"]["environment"]

    assert ingestion_env["INGEST_API_TOKEN"] == "${INGEST_API_TOKEN:?Set INGEST_API_TOKEN in .env}"
    assert soc_env["SOC_MODE"] == "demo"
    assert soc_env["DEMO_INGEST_TOKEN"] == "${SOC_API_TOKEN:?Set SOC_API_TOKEN in .env}"
    assert soc_env["DEMO_READ_TOKEN"] == "${SOC_API_READ_TOKEN:?Set SOC_API_READ_TOKEN in .env}"
    assert soc_env["DEMO_VERIFIER_TOKEN"] == "${SOC_VERIFIER_TOKEN:-}"
    assert soc_env["DEMO_CANDIDATE_WRITE_TOKEN"] == "${SOC_CANDIDATE_WRITE_TOKEN:-}"
    assert "SOC_API_TOKEN" not in soc_env
    assert "SOC_API_READ_TOKEN" not in soc_env
    assert relay_env["SOC_API_TOKEN"] == soc_env["DEMO_INGEST_TOKEN"]
    assert ingestion_env["EVENT_DATABASE_ENCRYPTION_KEY"] == "${EVENT_DATABASE_ENCRYPTION_KEY:?Set EVENT_DATABASE_ENCRYPTION_KEY in .env}"
    assert soc_env["SOC_DATABASE_ENCRYPTION_KEY"] == "${SOC_DATABASE_ENCRYPTION_KEY:?Set SOC_DATABASE_ENCRYPTION_KEY in .env}"
    assert neo4j_env["NEO4J_PASSWORD"] == "${NEO4J_PASSWORD:?Set NEO4J_PASSWORD in .env}"

    compose_text = COMPOSE_PATH.read_text(encoding="utf-8")
    assert "chain2wire-local-development-only" not in compose_text
    assert "chain2wire_local_only" not in compose_text



def test_relay_runtime_workflow_generates_required_compose_secrets_ephemerally():
    workflow_path = ROOT / ".github" / "workflows" / "relay-runtime-smoke.yml"
    workflow = workflow_path.read_text(encoding="utf-8")

    assert "secrets.token_hex(32)" in workflow
    assert "GITHUB_ENV" in workflow
    for name in (
        "NEO4J_PASSWORD",
        "INGEST_API_TOKEN",
        "EVENT_DATABASE_ENCRYPTION_KEY",
        "SOC_DATABASE_ENCRYPTION_KEY",
        "SOC_API_TOKEN",
        "SOC_API_READ_TOKEN",
    ):
        assert name in workflow
    assert "chain2wire-local-development-only" not in workflow


def test_demo_compose_validation_provides_distinct_verifier_and_candidate_tokens():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert workflow.count('DEMO_VERIFIER_TOKEN: "ci-demo-verifier-token-only-0123456789abcdef"') == 2
    assert workflow.count('DEMO_CANDIDATE_WRITE_TOKEN: "ci-demo-candidate-write-only-0123456789abcdef"') == 2


def test_live_overlay_starts_dashboard_on_a_separate_loopback_only_network():
    overlay_path = ROOT / "compose.live.yaml"
    overlay = yaml.safe_load(overlay_path.read_text(encoding="utf-8"))
    services = overlay["services"]
    dashboard = services["live-dashboard"]
    api = services["live-api"]

    assert dashboard["profiles"] == ["live"]
    assert dashboard["build"]["context"] == "./dashboard"
    assert dashboard["environment"] == {
        "NODE_ENV": "production",
        "LIVE_SOC_API_BASE_URL": "http://live-api:8010",
    }
    assert dashboard["ports"] == ["127.0.0.1:${LIVE_DASHBOARD_PORT:-3000}:3000"]
    assert api["ports"] == ["127.0.0.1:8010:8010"]
    api_command = api["command"]
    assert api_command[api_command.index("--timeout-keep-alive") + 1] == "30"
    assert dashboard["depends_on"]["live-api"]["condition"] == "service_healthy"
    assert dashboard["networks"] == ["live_dashboard_private", "live_host_access"]
    assert api["networks"] == ["live_private", "live_dashboard_private", "live_host_access"]
    assert overlay["networks"]["live_dashboard_private"]["internal"] is True
    assert overlay["networks"]["live_private"]["internal"] is True
    host_access = overlay["networks"]["live_host_access"]
    assert host_access["driver"] == "bridge"
    assert host_access["driver_opts"]["com.docker.network.bridge.enable_ip_masquerade"] == "false"
    assert "internal" not in host_access
    assert "LIVE_POSTGRES_PASSWORD" not in dashboard["environment"]
    assert "LIVE_S3_SECRET_ACCESS_KEY" not in dashboard["environment"]
    assert "SOC_JWT_SIGNING_KEYS" not in dashboard["environment"]


def test_dashboard_container_build_excludes_env_files_and_prunes_dev_dependencies():
    docker_context = ROOT / "dashboard"
    ignore = (docker_context / ".dockerignore").read_text(encoding="utf-8")
    dockerfile = (docker_context / "Dockerfile").read_text(encoding="utf-8")

    assert ".env.*" in ignore
    assert "node_modules" in ignore
    assert "COPY package.json ./" in dockerfile
    assert "npm prune --omit=dev" in dockerfile


def test_demo_and_live_object_store_use_pinned_silo_with_shell_capable_mc_init():
    expected_silo = (
        "docker.io/pgsty/silo:RELEASE.2026-12-07T07-00-00Z"
        "@sha256:03a0c8c46c8d171499b7a7765aaea4e868b1efa6c2706b792f863ceffcf3a293"
    )
    helper_image = "chain2wire-object-store-init:2026.12.07"
    dockerfile = (ROOT / "docker" / "object-store-init.Dockerfile").read_text(encoding="utf-8")

    for mode in ("demo", "live"):
        overlay = yaml.safe_load(
            (ROOT / f"compose.{mode}.yaml").read_text(encoding="utf-8")
        )
        services = overlay["services"]
        assert services[f"{mode}-minio"]["image"] == expected_silo
        init = services[f"{mode}-storage-init"]
        assert init["image"] == helper_image
        assert init["build"] == {
            "context": ".",
            "dockerfile": "docker/object-store-init.Dockerfile",
        }
        assert init["entrypoint"][0:2] == ["/bin/sh", f"/scripts/bootstrap_{mode}_storage.sh"]
        assert "minio/minio:" not in (ROOT / f"compose.{mode}.yaml").read_text(encoding="utf-8")
        assert "minio/mc:" not in (ROOT / f"compose.{mode}.yaml").read_text(encoding="utf-8")

    assert "FROM docker.io/pgsty/mc:RELEASE.2026-12-07T07-00-00Z@" in dockerfile
    assert "FROM docker.io/library/alpine:3.25.0" in dockerfile
    assert "COPY --from=mcli /usr/bin/mc /usr/local/bin/mc" in dockerfile
    assert 'ENTRYPOINT ["/bin/sh"]' in dockerfile


def test_demo_and_live_storage_bootstrap_retry_alias_creation_until_object_store_is_ready():
    cases = {
        "demo": "http://demo-minio:9000",
        "live": "http://live-minio:9000",
    }
    for mode, endpoint in cases.items():
        script = (
            ROOT / "scripts" / f"bootstrap_{mode}_storage.sh"
        ).read_text(encoding="utf-8")
        alias = mode
        retry_block = script.split(f"until mc alias set {alias} ", 1)[1].split("done", 1)[0]
        assert endpoint in retry_block
        assert '"$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"' in retry_block
        assert f"&& mc ls {alias} >/dev/null 2>&1" in retry_block
        assert 'if [ "$attempt" -ge 60 ]; then' in retry_block
        assert "sleep 2" in retry_block
        assert f"mc alias set {alias} " not in script.split("attempt=0", 1)[0]


def test_demo_api_receives_all_mode_scoped_runtime_credentials():
    overlay = yaml.safe_load((ROOT / "compose.demo.yaml").read_text(encoding="utf-8"))
    environment = overlay["services"]["demo-api"]["environment"]

    for name in (
        "DEMO_INGEST_TOKEN",
        "DEMO_READ_TOKEN",
        "DEMO_OPERATOR_TOKEN",
        "DEMO_RESET_TOKEN",
    ):
        assert environment[name] == f"${{{name}:?Set {name}}}"


def test_demo_loopback_ports_use_a_host_access_bridge_without_changing_private_data_network():
    overlay = yaml.safe_load((ROOT / "compose.demo.yaml").read_text(encoding="utf-8"))
    services = overlay["services"]
    api = services["demo-api"]
    dashboard = services["demo-dashboard"]

    assert api["ports"] == ["127.0.0.1:${DEMO_API_PORT:-8002}:8002"]
    assert dashboard["ports"] == ["${DEMO_DASHBOARD_BIND:-127.0.0.1}:${DEMO_DASHBOARD_PORT:-3000}:3000"]
    assert api["networks"] == ["demo_private", "demo_dashboard_private", "demo_host_access"]
    assert dashboard["networks"] == ["demo_dashboard_private", "demo_host_access"]
    assert overlay["networks"]["demo_private"]["internal"] is True
    assert overlay["networks"]["demo_dashboard_private"]["internal"] is True
    host_access = overlay["networks"]["demo_host_access"]
    assert host_access["driver"] == "bridge"
    assert host_access["driver_opts"]["com.docker.network.bridge.enable_ip_masquerade"] == "false"
    assert "internal" not in host_access
