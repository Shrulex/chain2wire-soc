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
        "redpanda",
        "neo4j",
        "anvil",
        "ingestion-api",
        "zeek-sensor",
    }
    for name in ("redpanda", "neo4j", "anvil", "ingestion-api"):
        assert "full-lab" in services[name]["profiles"]
    assert "zeek-offline" in services["zeek-sensor"]["profiles"]


def test_neo4j_healthcheck_uses_the_configured_password():
    neo4j = load_compose()["services"]["neo4j"]
    environment = neo4j["environment"]
    healthcheck = " ".join(neo4j["healthcheck"]["test"])

    expected_password = "${NEO4J_PASSWORD:-chain2wire_local_only}"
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
