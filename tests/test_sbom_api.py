from __future__ import annotations

import json

from fastapi.testclient import TestClient

from services.soc import main as soc_main
from services.soc.malicious_package_feed import DATASET_COMMIT, parse_datadog_manifest, sync_datadog_manifests


def bom_bytes():
    return json.dumps({
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "components": [{
            "type": "library",
            "name": "jinja2",
            "version": "2.4.1",
            "purl": "pkg:pypi/jinja2@2.4.1",
            "bom-ref": "pkg-jinja2",
        }],
    }).encode()


def test_sbom_endpoint_parses_locally_without_external_lookup_or_persistence(tmp_path, monkeypatch):
    app = soc_main.create_app(database_path=str(tmp_path / "soc.sqlite3"))
    monkeypatch.setattr(
        soc_main,
        "query_osv",
        lambda _packages: (_ for _ in ()).throw(AssertionError("OSV must not be called")),
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/sbom/analyze",
            content=bom_bytes(),
            headers={
                "X-SBOM-Format": "auto",
                "X-Allow-External-OSV": "false",
            },
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["external_lookup"] == "not_requested"
    assert payload["package_count"] == 1
    assert payload["persistence"] == "not_stored"
    assert payload["packages"][0]["package"]["name"] == "jinja2"
    assert payload["packages"][0]["vulnerabilities"] == []
    assert payload["packages"][0]["malicious_package_intel"]["status"] == "not_imported"
    assert payload["malicious_package_catalog_checked"] is False
    assert app.state.store.list_incidents() == []
    app.state.store.close()


def test_sbom_endpoint_requires_explicit_external_lookup_and_marks_kev_unavailable(tmp_path, monkeypatch):
    app = soc_main.create_app(database_path=str(tmp_path / "soc.sqlite3"))

    def fake_lookup(packages):
        assert len(packages) == 1
        return {
            "source": "https://osv.dev",
            "query_count": 1,
            "vulnerability_count": 1,
            "packages": [{
                "package": packages[0].to_dict(),
                "vulnerabilities": [{
                    "id": "PYSEC-2014-8",
                    "aliases": ["CVE-2014-0012"],
                    "summary": "Historical vulnerability",
                    "details": "",
                    "modified": None,
                    "references": [],
                }],
            }],
        }

    monkeypatch.setattr(soc_main, "query_osv", fake_lookup)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/sbom/analyze",
            content=bom_bytes(),
            headers={
                "X-SBOM-Format": "cyclonedx",
                "X-Allow-External-OSV": "true",
            },
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["external_lookup"] == "osv_completed"
    assert payload["vulnerability_count"] == 1
    assert payload["kev_catalog_checked"] is False
    assert payload["packages"][0]["vulnerabilities"][0]["cisa_kev"] is None
    assert payload["context_only"] is True
    assert payload["persistence"] == "not_stored"
    assert app.state.store.list_incidents() == []
    app.state.store.close()


def test_sbom_endpoint_is_authenticated_for_remote_clients_and_bounds_upload(tmp_path):
    app = soc_main.create_app(database_path=str(tmp_path / "soc.sqlite3"), api_token="secret")
    with TestClient(app) as client:
        denied = client.post(
            "/api/v1/sbom/analyze",
            content=bom_bytes(),
            headers={"X-Allow-External-OSV": "false"},
        )
        oversized = client.post(
            "/api/v1/sbom/analyze",
            content=b"x" * (2 * 1024 * 1024 + 1),
            headers={"Authorization": "Bearer secret", "X-Allow-External-OSV": "false"},
        )
    assert denied.status_code == 401
    assert oversized.status_code == 413
    app.state.store.close()


def test_sbom_endpoint_rejects_invalid_bom(tmp_path):
    app = soc_main.create_app(database_path=str(tmp_path / "soc.sqlite3"))
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/sbom/analyze",
            content=b'{"bomFormat":"CycloneDX","specVersion":"1.2","components":[]}',
            headers={"X-Allow-External-OSV": "false"},
        )
    assert response.status_code == 422
    app.state.store.close()


def test_sbom_local_mode_cross_checks_imported_datadog_manifest_without_external_lookup(tmp_path):
    app = soc_main.create_app(database_path=str(tmp_path / "soc.sqlite3"))
    npm = parse_datadog_manifest(
        b'{"unused-package":null}',
        "npm",
        source_url="https://raw.githubusercontent.com/example/npm.json",
    )
    pypi = parse_datadog_manifest(
        b'{"Jinja2":["2.4.1"]}',
        "PyPI",
        source_url="https://raw.githubusercontent.com/example/pypi.json",
    )
    sync_datadog_manifests(
        app.state.store,
        {
            "source_repo": "DataDog/malicious-software-packages-dataset",
            "source_commit": DATASET_COMMIT,
            "fetched_at": "2026-12-11T00:00:00+00:00",
            "manifests": {"npm": npm, "PyPI": pypi},
        },
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/sbom/analyze",
            content=bom_bytes(),
            headers={
                "X-SBOM-Format": "auto",
                "X-Allow-External-OSV": "false",
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["external_lookup"] == "not_requested"
    assert payload["malicious_package_catalog_checked"] is True
    assert payload["malicious_package_match_count"] == 1
    intel = payload["packages"][0]["malicious_package_intel"]
    assert intel["matched"] is True
    assert intel["status"] == "compromised_version"
    assert intel["source_commit"] == DATASET_COMMIT
    assert app.state.store.list_incidents() == []
    app.state.store.close()
