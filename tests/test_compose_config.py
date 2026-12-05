from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
COMPOSE_PATH = ROOT / "docker-compose.yml"


def load_compose():
    return yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))


def test_compose_file_parses_and_services_are_opt_in():
    compose = load_compose()

    assert set(compose["services"]) == {"redpanda", "neo4j"}
    for service in compose["services"].values():
        assert "full-lab" in service["profiles"]


def test_neo4j_healthcheck_uses_the_configured_password():
    neo4j = load_compose()["services"]["neo4j"]
    environment = neo4j["environment"]
    healthcheck = " ".join(neo4j["healthcheck"]["test"])

    expected_password = "${NEO4J_PASSWORD:-chain2wire_local_only}"
    assert environment["NEO4J_AUTH"] == f"neo4j/{expected_password}"
    assert environment["NEO4J_PASSWORD"] == expected_password
    assert "$$NEO4J_PASSWORD" in healthcheck
    assert "$$$" not in healthcheck


def test_compose_does_not_mount_the_host_docker_socket():
    compose_text = COMPOSE_PATH.read_text(encoding="utf-8")
    assert "/var/run/docker.sock" not in compose_text
