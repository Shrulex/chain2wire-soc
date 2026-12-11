from __future__ import annotations

import json

import pytest

from services.soc import sbom


def cyclone_document():
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "metadata": {
            "component": {
                "type": "application",
                "name": "Example service",
                "version": "1.0.0",
                "components": [
                    {
                        "type": "library",
                        "name": "Jinja2",
                        "version": "2.4.1",
                        "purl": "pkg:pypi/jinja2@2.4.1",
                        "bom-ref": "pkg-jinja2",
                    }
                ],
            }
        },
        "components": [
            {
                "type": "library",
                "name": "requests",
                "version": "2.31.0",
                "purl": "pkg:pypi/requests@2.31.0",
                "bom-ref": "pkg-requests",
            },
            {
                "type": "library",
                "name": "unresolved vendor library",
                "version": "4.0",
            },
        ],
    }


def spdx_document():
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "Example inventory",
        "packages": [
            {
                "name": "jinja2",
                "SPDXID": "SPDXRef-Package-jinja2",
                "versionInfo": "2.4.1",
                "externalRefs": [
                    {
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl",
                        "referenceLocator": "pkg:pypi/jinja2@2.4.1",
                    }
                ],
            },
            {
                "name": "unknown package",
                "SPDXID": "SPDXRef-Package-unknown",
                "versionInfo": "NOASSERTION",
                "externalRefs": [],
            },
        ],
    }


def test_parses_cyclonedx_nested_and_root_components_without_retaining_source():
    raw = json.dumps(cyclone_document()).encode()
    parsed = sbom.parse_sbom(raw)
    assert parsed["format"] == "cyclonedx"
    assert parsed["component_count"] == 2
    assert parsed["package_count"] == 2
    assert {item.identity for item in parsed["packages"]} == {
        ("pypi", "jinja2", "2.4.1"),
        ("pypi", "requests", "2.31.0"),
    }
    assert any("no purl" in warning for warning in parsed["warnings"])
    assert "raw_content" not in parsed
    assert len(parsed["document_sha256"]) == 64


def test_parses_spdx_purl_and_uses_version_inside_purl_when_spdx_is_unasserted():
    parsed = sbom.parse_sbom(json.dumps(spdx_document()), source_format="spdx")
    assert parsed["package_count"] == 1
    package = parsed["packages"][0]
    assert package.ecosystem == "PyPI"
    assert package.name == "jinja2"
    assert package.version == "2.4.1"


@pytest.mark.parametrize(
    ("purl", "ecosystem", "name", "version"),
    [
        ("pkg:npm/%40scope/pkg@1.2.3", "npm", "@scope/pkg", "1.2.3"),
        ("pkg:maven/org.apache.logging/log4j@2.17.1", "Maven", "org.apache.logging:log4j", "2.17.1"),
        ("pkg:golang/github.com/example/module@v1.0.0", "Go", "github.com/example/module", "v1.0.0"),
    ],
)
def test_purl_identity_mapping(purl, ecosystem, name, version):
    assert sbom._parse_purl(purl) == (ecosystem, name, version)


def test_rejects_duplicate_properties_and_unsupported_bom_versions():
    duplicate = b'{"bomFormat":"CycloneDX","bomFormat":"SPDX"}'
    with pytest.raises(sbom.SbomError, match="duplicate JSON property"):
        sbom.parse_sbom(duplicate)

    unsupported = {"bomFormat": "CycloneDX", "specVersion": "1.3", "components": []}
    with pytest.raises(sbom.SbomError, match="1.4, 1.5 and 1.6"):
        sbom.parse_sbom(json.dumps(unsupported))


def test_rejects_version_conflicts_and_bounds_large_documents():
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "components": [{
            "type": "library",
            "version": "2.0",
            "purl": "pkg:pypi/example@1.0",
        }],
    }
    parsed = sbom.parse_sbom(json.dumps(document))
    assert parsed["package_count"] == 0
    assert any("conflicting" in warning for warning in parsed["warnings"])

    with pytest.raises(sbom.SbomError, match="2 MiB"):
        sbom.parse_sbom(b" " * (sbom.MAX_SBOM_BYTES + 1))


def test_spdx_without_package_urls_is_reported_not_guessed():
    document = {
        "spdxVersion": "SPDX-2.3",
        "packages": [{
            "name": "acme-library",
            "versionInfo": "5.4.1",
            "externalRefs": [],
        }],
    }
    parsed = sbom.parse_sbom(json.dumps(document))
    assert parsed["package_count"] == 0
    assert parsed["warnings"] == [
        "SPDX package has no supported purl and was not queried"
    ]


def test_osv_uses_querybatch_details_and_exact_kev_aliases(monkeypatch):
    package = sbom.SbomPackage(
        name="jinja2",
        version="2.4.1",
        ecosystem="PyPI",
        purl="pkg:pypi/jinja2@2.4.1",
        source_ref="SPDXRef-Package-jinja2",
    )
    calls = []

    def fake_request(url, *, method, payload, timeout):
        calls.append((url, method, payload))
        if method == "POST":
            assert payload["queries"] == [{"package": {"purl": "pkg:pypi/jinja2@2.4.1"}}]
            return {
                "results": [{
                    "vulns": [{"id": "PYSEC-2014-8", "modified": "2026-01-01T00:00:00Z"}]
                }]
            }
        return {
            "id": "PYSEC-2014-8",
            "modified": "2026-01-01T00:00:00Z",
            "summary": "An old Jinja2 vulnerability",
            "aliases": ["CVE-2014-0012"],
            "references": [{"url": "https://example.test/advisory"}],
        }

    monkeypatch.setattr(sbom, "_request_json", fake_request)
    result = sbom.query_osv([package])
    assert result["query_count"] == 1
    assert result["vulnerability_count"] == 1
    assert result["packages"][0]["vulnerabilities"][0]["aliases"] == ["CVE-2014-0012"]
    assert len(calls) == 2

    def kev_lookup(cve_id):
        assert cve_id == "CVE-2014-0012"
        return {"cve_id": cve_id, "ransomware_campaign": "Unknown"}

    sbom.match_kev_context(result, kev_lookup, kev_available=True)
    vuln = result["packages"][0]["vulnerabilities"][0]
    assert vuln["cisa_kev"]["cve_id"] == "CVE-2014-0012"
    assert result["kev_match_count"] == 1


def test_osv_request_errors_fail_closed(monkeypatch):
    package = sbom.SbomPackage("jinja2", "2.4.1", "PyPI", None, None)

    def invalid(url, *, method, payload, timeout):
        raise sbom.OsvLookupError("OSV returned HTTP 503")

    monkeypatch.setattr(sbom, "_request_json", invalid)
    with pytest.raises(sbom.OsvLookupError, match="HTTP 503"):
        sbom.query_osv([package])


def test_kev_absence_is_explicit_and_never_invented():
    result = {"packages": [{"vulnerabilities": [{"aliases": ["CVE-2014-0012"]}]}]}
    sbom.match_kev_context(result, lambda _cve: None, kev_available=False)
    assert result["packages"][0]["vulnerabilities"][0]["cisa_kev"] is None
    assert result["kev_catalog_checked"] is False
    assert result["kev_match_count"] == 0
