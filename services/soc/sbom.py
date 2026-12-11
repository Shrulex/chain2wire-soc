"""Bounded CycloneDX/SPDX SBOM parsing and opt-in OSV vulnerability lookup.

SBOM bytes are parsed in memory and are never persisted. Package identities and
versions are sent to OSV only when the caller explicitly opts in. Results are
context only; they do not create incidents or alter SOC verdicts.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlparse
from urllib.request import Request, urlopen

MAX_SBOM_BYTES = 2 * 1024 * 1024
MAX_SBOM_COMPONENTS = 5_000
MAX_OSV_PACKAGES = 2_000
OSV_BATCH_SIZE = 100
MAX_OSV_VULNERABILITIES = 2_000
MAX_OSV_PAGES_PER_BATCH = 10
MAX_OSV_RESPONSE_BYTES = 1024 * 1024
OSV_QUERYBATCH_URL = "https://api.osv.dev/v1/querybatch"
OSV_VULN_URL = "https://api.osv.dev/v1/vulns/"
SUPPORTED_CYCLONEDX_MAJOR = 1
SUPPORTED_CYCLONEDX_MINORS = {4, 5, 6}
SUPPORTED_SPDX_VERSIONS = {"SPDX-2.2", "SPDX-2.3"}

PURL_ECOSYSTEMS = {
    "pypi": "PyPI",
    "npm": "npm",
    "maven": "Maven",
    "golang": "Go",
    "nuget": "NuGet",
    "gem": "RubyGems",
    "cargo": "crates.io",
    "deb": "Debian",
    "apk": "Alpine",
    "composer": "Packagist",
    "hex": "Hex",
    "pub": "Pub",
    "swift": "SwiftURL",
}


class SbomError(ValueError):
    """The supplied SBOM is unsupported, malformed, or unsafe to process."""


class OsvLookupError(RuntimeError):
    """The public OSV vulnerability lookup failed or returned invalid data."""


@dataclass(frozen=True, slots=True)
class SbomPackage:
    name: str
    version: str
    ecosystem: str
    purl: str | None
    source_ref: str | None

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.ecosystem.casefold(), self.name.casefold(), self.version)

    def osv_query(self) -> dict[str, Any]:
        if self.purl and _purl_has_version(self.purl):
            return {"package": {"purl": self.purl}}
        query: dict[str, Any] = {
            "package": {"name": self.name, "ecosystem": self.ecosystem},
            "version": self.version,
        }
        if self.purl:
            query["package"]["purl"] = _purl_without_version(self.purl)
        return query

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "ecosystem": self.ecosystem,
            "purl": self.purl,
            "source_ref": self.source_ref,
        }


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SbomError(f"duplicate JSON property: {key}")
        result[key] = value
    return result


def _purl_has_version(purl: str) -> bool:
    path = purl.split("#", 1)[0].split("?", 1)[0].removeprefix("pkg:")
    if "/" not in path:
        return False
    last = path.rsplit("/", 1)[-1]
    return "@" in last


def _purl_without_version(purl: str) -> str:
    before_fragment, *fragment = purl.split("#", 1)
    before_query, *query = before_fragment.split("?", 1)
    prefix, path = before_query.split(":", 1)
    segments = path.split("/")
    if segments and "@" in segments[-1]:
        segments[-1] = segments[-1].rsplit("@", 1)[0]
    result = prefix + ":" + "/".join(segments)
    if query:
        result += "?" + query[0]
    if fragment:
        result += "#" + fragment[0]
    return result


def _parse_purl(purl: Any) -> tuple[str, str, str | None]:
    if not isinstance(purl, str) or len(purl) > 2048 or not purl.startswith("pkg:"):
        raise SbomError("package purl must be a valid pkg: URL of at most 2048 characters")
    value = purl.strip()
    without_fragment = value.split("#", 1)[0]
    path_and_query = without_fragment.split("?", 1)[0]
    try:
        package_type, path = path_and_query[4:].split("/", 1)
    except ValueError as exc:
        raise SbomError("package purl must include a type and package name") from exc
    ecosystem = PURL_ECOSYSTEMS.get(package_type.casefold())
    if ecosystem is None:
        raise SbomError(f"unsupported package URL type: {package_type}")
    segments = path.split("/")
    version: str | None = None
    if segments and "@" in segments[-1]:
        encoded_name, encoded_version = segments[-1].rsplit("@", 1)
        segments[-1] = encoded_name
        version = unquote(encoded_version)
    decoded = [unquote(item) for item in segments]
    if not decoded or any(not item or item in {".", ".."} for item in decoded):
        raise SbomError("package purl contains an empty or invalid name segment")
    if any(any(ord(c) < 32 or ord(c) == 127 for c in item) for item in decoded):
        raise SbomError("package purl contains control characters")
    if package_type.casefold() == "maven":
        if len(decoded) < 2:
            raise SbomError("Maven purl must include group and artifact")
        name = ".".join(decoded[:-1]) + ":" + decoded[-1]
    else:
        name = "/".join(decoded)
    if len(name) > 512 or (version is not None and len(version) > 256):
        raise SbomError("package name or version exceeds the supported length")
    return ecosystem, name, version


def _text(value: Any, field: str, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise SbomError(f"{field} must be non-empty text of at most {maximum} characters")
    value = value.strip()
    if any(ord(c) < 32 and c not in "\t\n\r" for c in value):
        raise SbomError(f"{field} contains control characters")
    return value


def _package_from_purl(purl: Any, version_field: Any, source_ref: Any) -> SbomPackage:
    ecosystem, name, purl_version = _parse_purl(purl)
    version_value = version_field
    if isinstance(version_value, str) and version_value.strip().upper() in {"NOASSERTION", "NONE", "UNKNOWN"}:
        version_value = None
    version = _text(version_value, "component version", 256) if version_value is not None else purl_version
    if not version:
        raise SbomError(f"package {name!r} has no pinned version; version-range analysis is not supported")
    if purl_version and version_field and version != purl_version:
        raise SbomError(f"package {name!r} has conflicting purl and component versions")
    if any(ord(c) < 32 or ord(c) == 127 for c in version):
        raise SbomError("package version contains control characters")
    normalized_ref = None if source_ref is None else _text(source_ref, "package reference", 256)
    return SbomPackage(name=name, version=version, ecosystem=ecosystem, purl=str(purl), source_ref=normalized_ref)


def _cyclonedx_packages(document: dict[str, Any]) -> tuple[list[SbomPackage], list[str]]:
    version = _text(document.get("specVersion"), "CycloneDX specVersion", 16)
    try:
        major, minor = (int(part) for part in version.split(".", 1))
    except (ValueError, TypeError) as exc:
        raise SbomError("CycloneDX specVersion must use major.minor notation") from exc
    if major != SUPPORTED_CYCLONEDX_MAJOR or minor not in SUPPORTED_CYCLONEDX_MINORS:
        raise SbomError("supported CycloneDX JSON spec versions are 1.4, 1.5 and 1.6")
    packages: list[SbomPackage] = []
    warnings: list[str] = []
    pending: list[dict[str, Any]] = []
    metadata = document.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("component"), dict):
        pending.append(metadata["component"])
    components = document.get("components", [])
    if not isinstance(components, list):
        raise SbomError("CycloneDX components must be an array")
    pending.extend(components)
    while pending:
        if len(pending) > MAX_SBOM_COMPONENTS:
            raise SbomError(f"SBOM contains more than {MAX_SBOM_COMPONENTS} components")
        component = pending.pop(0)
        if not isinstance(component, dict):
            warnings.append("ignored non-object CycloneDX component")
            continue
        nested = component.get("components", [])
        if nested:
            if not isinstance(nested, list):
                warnings.append("ignored nested component list with invalid shape")
            else:
                pending.extend(nested)
        purl = component.get("purl")
        if not purl:
            warnings.append("component has no purl and was not queried")
            continue
        try:
            package = _package_from_purl(purl, component.get("version"), component.get("bom-ref"))
            packages.append(package)
        except SbomError as exc:
            warnings.append(str(exc)[:256])
    return packages, warnings


def _spdx_packages(document: dict[str, Any]) -> tuple[list[SbomPackage], list[str]]:
    version = _text(document.get("spdxVersion"), "SPDX spdxVersion", 16)
    if version not in SUPPORTED_SPDX_VERSIONS:
        raise SbomError("supported SPDX JSON versions are SPDX-2.2 and SPDX-2.3")
    source_packages = document.get("packages")
    if not isinstance(source_packages, list):
        raise SbomError("SPDX packages must be an array")
    if len(source_packages) > MAX_SBOM_COMPONENTS:
        raise SbomError(f"SBOM contains more than {MAX_SBOM_COMPONENTS} packages")
    packages: list[SbomPackage] = []
    warnings: list[str] = []
    for item in source_packages:
        if not isinstance(item, dict):
            warnings.append("ignored non-object SPDX package")
            continue
        refs = item.get("externalRefs", [])
        if not isinstance(refs, list):
            warnings.append("ignored SPDX package with malformed externalRefs")
            continue
        purls = [
            ref.get("referenceLocator")
            for ref in refs
            if isinstance(ref, dict)
            and str(ref.get("referenceType", "")).casefold() in {"purl", "package-manager"}
            and isinstance(ref.get("referenceLocator"), str)
            and ref.get("referenceLocator", "").startswith("pkg:")
        ]
        if not purls:
            warnings.append("SPDX package has no supported purl and was not queried")
            continue
        if len(set(purls)) > 1:
            warnings.append("SPDX package has conflicting purls and was not queried")
            continue
        try:
            packages.append(_package_from_purl(
                purls[0], item.get("versionInfo"), item.get("SPDXID")
            ))
        except SbomError as exc:
            warnings.append(str(exc)[:256])
    return packages, warnings


def parse_sbom(raw: bytes | str, *, source_format: str = "auto") -> dict[str, Any]:
    """Parse CycloneDX 1.4–1.6 or SPDX 2.2–2.3 JSON without storing the input."""
    payload = raw.encode("utf-8") if isinstance(raw, str) else bytes(raw)
    if not payload:
        raise SbomError("SBOM upload is empty")
    if len(payload) > MAX_SBOM_BYTES:
        raise SbomError("SBOM exceeds the 2 MiB upload limit")
    try:
        document = json.loads(
            payload.decode("utf-8-sig", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(SbomError(f"invalid JSON constant {value}")),
        )
    except SbomError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise SbomError("SBOM must be a valid UTF-8 JSON document without duplicate keys") from exc
    if not isinstance(document, dict):
        raise SbomError("SBOM document root must be a JSON object")
    detected = source_format.strip().casefold()
    if detected not in {"auto", "cyclonedx", "spdx"}:
        raise SbomError("SBOM format must be auto, cyclonedx or spdx")
    if detected == "auto":
        if document.get("bomFormat") == "CycloneDX":
            detected = "cyclonedx"
        elif isinstance(document.get("spdxVersion"), str) and document["spdxVersion"].startswith("SPDX-"):
            detected = "spdx"
        else:
            raise SbomError("could not detect CycloneDX or SPDX JSON; select a supported format")
    if detected == "cyclonedx":
        if document.get("bomFormat") != "CycloneDX":
            raise SbomError("CycloneDX format requires bomFormat='CycloneDX'")
        packages, warnings = _cyclonedx_packages(document)
    else:
        packages, warnings = _spdx_packages(document)
    deduplicated: dict[tuple[str, str, str], SbomPackage] = {}
    for package in packages:
        deduplicated.setdefault(package.identity, package)
    normalized = list(deduplicated.values())
    if len(normalized) > MAX_OSV_PACKAGES:
        raise SbomError(f"SBOM contains more than {MAX_OSV_PACKAGES} scannable package versions")
    return {
        "format": detected,
        "document_sha256": hashlib.sha256(payload).hexdigest(),
        "component_count": len(packages),
        "package_count": len(normalized),
        "packages": normalized,
        "warnings": warnings[:100],
        "warnings_truncated": len(warnings) > 100,
    }


def _request_json(url: str, *, method: str, payload: dict[str, Any] | None, timeout: float) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/json",
            "User-Agent": "Chain2Wire-SOC-Research/0.1 (OSV SBOM assessment)",
            **({"Content-Type": "application/json"} if body is not None else {}),
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            final = urlparse(response.geturl())
            if final.scheme != "https" or final.hostname != "api.osv.dev":
                raise OsvLookupError("OSV request redirected to an untrusted destination")
            raw = response.read(MAX_OSV_RESPONSE_BYTES + 1)
    except OsvLookupError:
        raise
    except HTTPError as exc:
        raise OsvLookupError(f"OSV returned HTTP {exc.code}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise OsvLookupError(f"OSV request failed ({type(exc).__name__})") from exc
    if len(raw) > MAX_OSV_RESPONSE_BYTES:
        raise OsvLookupError("OSV response exceeded the 1 MiB response limit")
    try:
        decoded = json.loads(raw.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise OsvLookupError("OSV returned invalid UTF-8 JSON") from exc
    if not isinstance(decoded, dict):
        raise OsvLookupError("OSV returned an unexpected JSON shape")
    return decoded


def _lookup_osv_details(vulnerability_id: str, timeout: float) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", vulnerability_id):
        raise OsvLookupError("OSV returned an invalid vulnerability identifier")
    detail = _request_json(
        OSV_VULN_URL + quote(vulnerability_id, safe=""),
        method="GET",
        payload=None,
        timeout=timeout,
    )
    if detail.get("id") != vulnerability_id:
        raise OsvLookupError("OSV vulnerability detail ID did not match the requested ID")
    aliases = detail.get("aliases", [])
    if not isinstance(aliases, list) or any(not isinstance(item, str) for item in aliases):
        aliases = []
    return {
        "id": vulnerability_id,
        "modified": str(detail.get("modified", ""))[:64] or None,
        "summary": str(detail.get("summary", ""))[:512],
        "details": str(detail.get("details", ""))[:2048],
        "aliases": sorted({item.upper() for item in aliases if re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,19}", item, re.I)}),
        "references": [
            str(ref.get("url"))[:512]
            for ref in detail.get("references", [])[:10]
            if isinstance(ref, dict) and isinstance(ref.get("url"), str)
            and ref.get("url", "").startswith("https://")
        ] if isinstance(detail.get("references", []), list) else [],
    }


def query_osv(packages: list[SbomPackage], *, timeout: float = 12.0) -> dict[str, Any]:
    """Query OSV in bounded batches, paginate, then retrieve full unique records."""
    if timeout <= 0 or timeout > 30:
        raise OsvLookupError("OSV timeout must be between 0 and 30 seconds")
    if len(packages) > MAX_OSV_PACKAGES:
        raise OsvLookupError(f"OSV lookup is limited to {MAX_OSV_PACKAGES} package versions")
    by_package: list[dict[str, Any]] = [
        {"package": package.to_dict(), "vulnerabilities": []}
        for package in packages
    ]
    all_details: dict[str, dict[str, Any]] = {}
    for start in range(0, len(packages), OSV_BATCH_SIZE):
        subset = packages[start:start + OSV_BATCH_SIZE]
        queries = [package.osv_query() for package in subset]
        page_results: list[list[dict[str, Any]]] = [[] for _ in subset]
        next_tokens: dict[int, str] = {}
        for page_index in range(MAX_OSV_PAGES_PER_BATCH):
            if page_index == 0:
                request_queries = queries
                active_indices = list(range(len(subset)))
            else:
                active_indices = sorted(next_tokens)
                request_queries = [
                    {**queries[index], "page_token": next_tokens[index]}
                    for index in active_indices
                ]
            if not request_queries:
                break
            response = _request_json(
                OSV_QUERYBATCH_URL,
                method="POST",
                payload={"queries": request_queries},
                timeout=timeout,
            )
            results = response.get("results")
            if not isinstance(results, list) or len(results) != len(request_queries):
                raise OsvLookupError("OSV querybatch response count did not match the request")
            next_tokens = {}
            for local_index, result in enumerate(results):
                if not isinstance(result, dict):
                    raise OsvLookupError("OSV querybatch contains a malformed result")
                global_index = active_indices[local_index]
                vulns = result.get("vulns", [])
                if not isinstance(vulns, list):
                    raise OsvLookupError("OSV querybatch vulnerability list is malformed")
                page_results[global_index].extend(
                    item for item in vulns
                    if isinstance(item, dict) and isinstance(item.get("id"), str)
                )
                token = result.get("next_page_token")
                if token:
                    if not isinstance(token, str) or len(token) > 2048:
                        raise OsvLookupError("OSV returned an invalid pagination token")
                    next_tokens[global_index] = token
            if page_index == MAX_OSV_PAGES_PER_BATCH - 1 and next_tokens:
                raise OsvLookupError("OSV result pagination exceeded the 10-page safety limit")
        for index, refs in enumerate(page_results):
            ids = sorted({
                str(ref["id"]) for ref in refs
                if re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", str(ref["id"]))
            })
            if len(ids) > MAX_OSV_VULNERABILITIES:
                raise OsvLookupError("OSV returned too many vulnerability IDs for one package")
            for vulnerability_id in ids:
                all_details.setdefault(vulnerability_id, {})
            by_package[start + index]["_vulnerability_ids"] = ids

    if len(all_details) > MAX_OSV_VULNERABILITIES:
        raise OsvLookupError(
            f"OSV returned more than {MAX_OSV_VULNERABILITIES} unique vulnerability records"
        )
    def fetch_one(vulnerability_id: str) -> tuple[str, dict[str, Any]]:
        return vulnerability_id, _lookup_osv_details(vulnerability_id, timeout)

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            for vulnerability_id, detail in executor.map(fetch_one, sorted(all_details)):
                all_details[vulnerability_id] = detail
    except OsvLookupError:
        raise
    except Exception as exc:
        raise OsvLookupError(f"OSV detail retrieval failed ({type(exc).__name__})") from exc

    for result in by_package:
        result["vulnerabilities"] = [
            all_details[vulnerability_id]
            for vulnerability_id in result.pop("_vulnerability_ids", [])
        ]
    return {
        "source": "https://osv.dev",
        "query_count": len(packages),
        "vulnerability_count": len(all_details),
        "packages": by_package,
    }


def match_kev_context(
    osv_result: dict[str, Any],
    kev_lookup: Any,
    *,
    kev_available: bool,
) -> dict[str, Any]:
    """Attach exact CVE-to-CISA KEV matches without inferring installed applicability."""
    if not kev_available:
        for package_result in osv_result.get("packages", []):
            for vulnerability in package_result.get("vulnerabilities", []):
                vulnerability["cisa_kev"] = None
        osv_result["kev_match_count"] = 0
        osv_result["kev_catalog_checked"] = False
        return osv_result
    matches: dict[str, dict[str, Any]] = {}
    for package_result in osv_result.get("packages", []):
        for vulnerability in package_result.get("vulnerabilities", []):
            for cve_id in vulnerability.get("aliases", []):
                if cve_id not in matches:
                    entry = kev_lookup(cve_id)
                    matches[cve_id] = entry if isinstance(entry, dict) else {}
            vulnerability["cisa_kev"] = matches.get(
                next((cve for cve in vulnerability.get("aliases", []) if matches.get(cve)), ""),
                None,
            )
    osv_result["kev_match_count"] = sum(1 for value in matches.values() if value)
    osv_result["kev_catalog_checked"] = True
    return osv_result


def build_unscanned_report(parsed: dict[str, Any]) -> dict[str, Any]:
    """Return parsed inventory identity without sending it to a third party."""
    return {
        "format": parsed["format"],
        "document_sha256": parsed["document_sha256"],
        "component_count": parsed["component_count"],
        "package_count": parsed["package_count"],
        "packages": [
            {"package": package.to_dict(), "vulnerabilities": []}
            for package in parsed["packages"]
        ],
        "warnings": parsed["warnings"],
        "warnings_truncated": parsed["warnings_truncated"],
        "external_lookup": "not_requested",
        "vulnerability_count": 0,
        "kev_match_count": 0,
        "kev_catalog_checked": False,
        "context_only": True,
        "persistence": "not_stored",
    }
