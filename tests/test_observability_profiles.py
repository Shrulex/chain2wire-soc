from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml

from scripts.bootstrap_metrics_secrets import SecretBootstrapError, create_secret_bundle


ROOT = Path(__file__).resolve().parents[1]


def _yaml(path: str) -> dict:
    value = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def _prometheus_targets(path: str) -> set[str]:
    config = _yaml(path)
    return {
        target
        for job in config["scrape_configs"]
        for group in job["static_configs"]
        for target in group["targets"]
    }


def _ports(service: dict) -> list[str]:
    return [str(item) for item in service.get("ports", [])]


def _assert_restricted_monitoring_container(service: dict, expected_image: str) -> None:
    assert service["image"] == expected_image
    assert service["read_only"] is True
    assert "no-new-privileges:true" in service["security_opt"]
    assert service["cap_drop"] == ["ALL"]
    assert service["pids_limit"] == 128
    assert service["mem_limit"] in {"384m", "512m"}
    assert service["restart"] == "unless-stopped"
    assert service["tmpfs"]
    assert "--storage.tsdb.retention.time=7d" in service.get("command", []) or expected_image.startswith("grafana/")


def _mount_sources(service: dict) -> list[str]:
    return [str(item).split(":", 1)[0] for item in service.get("volumes", [])]


def test_demo_prometheus_scrapes_only_demo_api_targets_with_file_auth():
    config = _yaml("deploy/observability/demo/prometheus.yml")
    assert _prometheus_targets("deploy/observability/demo/prometheus.yml") == {
        "ingestion-api:8001",
        "soc-api:8002",
    }
    assert all(
        job["authorization"]["credentials_file"] == "/run/secrets/metrics-token"
        for job in config["scrape_configs"]
    )
    assert all(job["metrics_path"] == "/metrics" for job in config["scrape_configs"])


def test_live_prometheus_scrapes_only_live_api_target_with_file_auth():
    config = _yaml("deploy/observability/live/prometheus.yml")
    assert _prometheus_targets("deploy/observability/live/prometheus.yml") == {"live-api:8010"}
    assert config["scrape_configs"][0]["authorization"]["credentials_file"] == (
        "/run/secrets/metrics-token"
    )


def test_demo_and_live_grafana_datasources_and_dashboards_do_not_cross_modes():
    demo_source = _yaml("deploy/observability/demo/grafana-datasource.yml")
    live_source = _yaml("deploy/observability/live/grafana-datasource.yml")
    assert demo_source["datasources"][0]["uid"] == "chain2wire-demo-prometheus"
    assert live_source["datasources"][0]["uid"] == "chain2wire-live-prometheus"
    assert "demo" in demo_source["datasources"][0]["name"].lower()
    assert "live" in live_source["datasources"][0]["name"].lower()

    demo_dashboard = json.loads(
        (ROOT / "deploy/observability/demo/dashboard.json").read_text(encoding="utf-8")
    )
    live_dashboard = json.loads(
        (ROOT / "deploy/observability/live/dashboard.json").read_text(encoding="utf-8")
    )
    assert demo_dashboard["uid"] == "chain2wire-demo-ops"
    assert live_dashboard["uid"] == "chain2wire-live-ops"
    demo_uids = {panel["datasource"]["uid"] for panel in demo_dashboard["panels"]}
    live_uids = {panel["datasource"]["uid"] for panel in live_dashboard["panels"]}
    assert demo_uids == {"chain2wire-demo-prometheus"}
    assert live_uids == {"chain2wire-live-prometheus"}


def test_demo_observability_compose_is_loopback_bound_and_network_isolated():
    compose = _yaml("compose.observability.demo.yaml")
    services = compose["services"]
    gid = chr(36) + "{OBSERVABILITY_GID:?Set OBSERVABILITY_GID to the WSL primary group ID}"
    kafka_gid = chr(36) + "{KAFKA_CERT_GID:-1000}"
    assert services["prometheus-demo"]["profiles"] == ["observability-demo"]
    assert services["grafana-demo"]["profiles"] == ["observability-demo"]
    _assert_restricted_monitoring_container(services["prometheus-demo"], "prom/prometheus:v3.17.0")
    _assert_restricted_monitoring_container(services["grafana-demo"], "grafana/grafana:13.4.0")
    assert services["prometheus-demo"]["networks"] == ["default", "demo_observability"]
    assert services["grafana-demo"]["networks"] == ["demo_observability"]
    assert set(_ports(services["prometheus-demo"])) == {"127.0.0.1:9090:9090"}
    assert set(_ports(services["grafana-demo"])) == {"127.0.0.1:3030:3000"}
    assert gid in services["prometheus-demo"]["group_add"]
    assert gid in services["grafana-demo"]["group_add"]
    assert all(
        port.startswith("127.0.0.1:")
        for service in services.values()
        for port in _ports(service)
    )
    assert compose["networks"]["demo_observability"]["internal"] is True

    for service_name in ("ingestion-api", "soc-api"):
        assert services[service_name]["environment"]["METRICS_AUTH_TOKEN_FILE"] == (
            "/run/secrets/metrics-token"
        )
        assert services[service_name]["environment"]["METRICS_AUTH_TOKEN_GID"] == gid
        assert gid in services[service_name]["group_add"]
        if service_name == "ingestion-api":
            assert kafka_gid in services[service_name]["group_add"]
        assert ".local-secrets/observability/demo-metrics-token" in _mount_sources(
            services[service_name]
        )
    assert ".local-secrets/observability/demo-metrics-token" in _mount_sources(
        services["prometheus-demo"]
    )
    assert ".local-secrets/observability/demo-grafana-admin" in _mount_sources(
        services["grafana-demo"]
    )


def test_live_observability_compose_only_attaches_scraper_to_live_private_network():
    compose = _yaml("compose.observability.live.yaml")
    services = compose["services"]
    gid = chr(36) + "{OBSERVABILITY_GID:?Set OBSERVABILITY_GID to the WSL primary group ID}"
    kafka_gid = chr(36) + "{KAFKA_CERT_GID:-1000}"
    assert services["prometheus-live"]["profiles"] == ["observability-live"]
    assert services["grafana-live"]["profiles"] == ["observability-live"]
    _assert_restricted_monitoring_container(services["prometheus-live"], "prom/prometheus:v3.17.0")
    _assert_restricted_monitoring_container(services["grafana-live"], "grafana/grafana:13.4.0")
    assert services["prometheus-live"]["networks"] == ["live_private", "live_observability"]
    assert services["grafana-live"]["networks"] == ["live_observability"]
    assert set(_ports(services["prometheus-live"])) == {"127.0.0.1:9091:9090"}
    assert set(_ports(services["grafana-live"])) == {"127.0.0.1:3300:3000"}
    assert gid in services["prometheus-live"]["group_add"]
    assert gid in services["grafana-live"]["group_add"]
    assert all(
        port.startswith("127.0.0.1:")
        for service in services.values()
        for port in _ports(service)
    )
    assert compose["networks"]["live_observability"]["internal"] is True

    live_api = services["live-api"]
    assert live_api["environment"]["METRICS_AUTH_TOKEN_FILE"] == "/run/secrets/metrics-token"
    assert live_api["environment"]["METRICS_AUTH_TOKEN_GID"] == gid
    assert gid in live_api["group_add"]
    assert kafka_gid in live_api["group_add"]
    assert ".local-secrets/observability/live-metrics-token" in _mount_sources(live_api)
    assert ".local-secrets/observability/live-metrics-token" in _mount_sources(
        services["prometheus-live"]
    )
    assert ".local-secrets/observability/live-grafana-admin" in _mount_sources(
        services["grafana-live"]
    )


def test_monitoring_secret_bootstrap_creates_distinct_private_group_mode_files(tmp_path):
    demo_metrics, demo_grafana = create_secret_bundle("demo", tmp_path / "secret-root")
    live_metrics, live_grafana = create_secret_bundle("live", tmp_path / "secret-root")

    values = [
        demo_metrics.read_text(encoding="utf-8").strip(),
        demo_grafana.read_text(encoding="utf-8").strip(),
        live_metrics.read_text(encoding="utf-8").strip(),
        live_grafana.read_text(encoding="utf-8").strip(),
    ]
    assert all(len(value) >= 40 for value in values)
    assert len(set(values)) == 4
    assert demo_metrics.name == "demo-metrics-token"
    assert demo_grafana.name == "demo-grafana-admin"
    assert live_metrics.name == "live-metrics-token"
    assert live_grafana.name == "live-grafana-admin"

    if os.name == "posix":
        assert (demo_metrics.parent.stat().st_mode & 0o777) == 0o700
        for path in (demo_metrics, demo_grafana, live_metrics, live_grafana):
            assert (path.stat().st_mode & 0o777) == 0o640
            assert path.stat().st_gid == os.getgid()


def test_monitoring_secret_bootstrap_refuses_overwrite_and_preserves_existing_values(tmp_path):
    directory = tmp_path / "secrets"
    metrics_path, grafana_path = create_secret_bundle("demo", directory)
    before = (metrics_path.read_bytes(), grafana_path.read_bytes())

    with pytest.raises(SecretBootstrapError, match="refusing to overwrite"):
        create_secret_bundle("demo", directory)

    assert (metrics_path.read_bytes(), grafana_path.read_bytes()) == before


def test_monitoring_secret_bootstrap_rolls_back_partial_bundle_without_deleting_existing_file(
    tmp_path,
):
    directory = tmp_path / "secrets"
    directory.mkdir()
    existing_grafana = directory / "live-grafana-admin"
    existing_grafana.write_text("operator-managed-value\n", encoding="utf-8")
    with pytest.raises(SecretBootstrapError, match="refusing to overwrite"):
        create_secret_bundle("live", directory)

    assert not (directory / "live-metrics-token").exists()
    assert existing_grafana.read_text(encoding="utf-8") == "operator-managed-value\n"


@pytest.mark.parametrize("mode", ["", "other", "../live"])
def test_monitoring_secret_bootstrap_rejects_unknown_modes(tmp_path, mode):
    with pytest.raises(SecretBootstrapError, match="exactly demo or live"):
        create_secret_bundle(mode, tmp_path / "secrets")


def test_monitoring_secret_bootstrap_rejects_symlinked_secret_directory(tmp_path):
    real_directory = tmp_path / "real"
    real_directory.mkdir()
    linked_directory = tmp_path / "linked"
    try:
        linked_directory.symlink_to(real_directory, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(SecretBootstrapError, match="not a symlink"):
        create_secret_bundle("demo", linked_directory)



@pytest.mark.skipif(os.name != "posix", reason="POSIX effective-user checks are unavailable")
def test_monitoring_secret_bootstrap_refuses_effective_root(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.bootstrap_metrics_secrets.os.geteuid", lambda: 0)
    monkeypatch.setattr("scripts.bootstrap_metrics_secrets.os.getgid", lambda: 1000)
    with pytest.raises(SecretBootstrapError, match="non-root"):
        create_secret_bundle("demo", tmp_path / "secrets")
    assert not (tmp_path / "secrets" / "demo-metrics-token").exists()
