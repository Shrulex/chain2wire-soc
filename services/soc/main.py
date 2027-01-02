"""FastAPI endpoints for CPU/mock provenance correlation and SOC triage."""
from __future__ import annotations

import hmac
import os
import re
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from shared.http_security import WriteRateLimitMiddleware
from shared.jwt_rbac import JwtAuthError, SocPrincipal, verify_authorization_header
from shared.request_body_limits import RequestBodyLimitMiddleware
from shared.request_logging import SafeRequestLoggingMiddleware
from services.soc.correlator import ProvenanceCorrelator
from services.soc.evidence_graph import build_evidence_graph
from services.observability import install_http_metrics
from services.soc.demo_fixtures import seed_demo_store
from services.soc.models import (
    CodeStaticCandidateBatchInput, CorrelateRequest, RecordInput, get_alert_id, get_record_id,
    get_record_type, get_scenario_id, parse_soc_record, summarize_record,
)
from services.soc.sarif import build_sarif
from services.soc.store import RecordConflictError, SQLiteSocStore
from services.soc.triage import run_dialectical_triage
from services.soc.sbom import (
    OsvLookupError, SbomError, build_unscanned_report, match_kev_context,
    parse_sbom, query_osv, MAX_SBOM_BYTES,
)
from services.soc.engine import SharedSocEngine
from services.soc.runtime import SocMode, SocModeSettings
from services.soc.postgres_store import PostgresSocStore
from services.soc.kafka_io import SocKafkaPublisher
from services.live.object_store import S3ObjectStore
from services.soc.demo_simulator import SCENARIOS, build_demo_scenario, list_demo_scenarios, new_run_id


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _attach_local_malicious_package_context(
    report: dict[str, Any],
    store: SQLiteSocStore,
) -> dict[str, Any]:
    """Attach local, version-aware package intelligence without external disclosure."""
    datadog_catalog = store.malicious_package_feed_status()
    openssf_catalog = store.openssf_malicious_package_feed_status()
    datadog_matches = 0
    openssf_matches = 0
    for item in report.get("packages", []):
        package = item.get("package", {})
        identity = {
            "ecosystem": str(package.get("ecosystem", "")),
            "name": str(package.get("name", "")),
            "version": str(package.get("version", "")),
        }
        datadog_result = store.lookup_malicious_package(**identity)
        openssf_result = store.lookup_openssf_malicious_package(**identity)
        item["malicious_package_intel"] = datadog_result
        item["openssf_malicious_package_intel"] = openssf_result
        datadog_matches += int(bool(datadog_result.get("matched")))
        openssf_matches += int(bool(openssf_result.get("matched")))
    report["malicious_package_catalog"] = datadog_catalog
    report["malicious_package_catalog_checked"] = bool(datadog_catalog.get("imported"))
    report["malicious_package_match_count"] = datadog_matches
    report["openssf_malicious_package_catalog"] = openssf_catalog
    report["openssf_malicious_package_catalog_checked"] = bool(openssf_catalog.get("imported"))
    report["openssf_malicious_package_match_count"] = openssf_matches
    report["all_source_malicious_package_match_count"] = datadog_matches + openssf_matches
    return report


def create_app(
    store: SQLiteSocStore | None = None,
    database_path: str | None = None,
    *,
    read_only: bool | None = None,
    seed_demo: bool | None = None,
    api_token: str | None = None,
    read_api_token: str | None = None,
    verifier_token: str | None = None,
    candidate_write_token: str | None = None,
    enable_write_rate_limit: bool = True,
    runtime_mode: SocMode | None = None,
    demo_publisher: Any | None = None,
    demo_object_store: Any | None = None,
) -> FastAPI:
    selected_mode = runtime_mode or SocMode.from_env()
    # The old SOC_DEMO_MODE flag only requests the legacy seeded fixture set;
    # SOC_MODE=demo is the new interactive examiner runtime.
    seed_fixtures = _env_flag("SOC_DEMO_MODE", False) if seed_demo is None else seed_demo
    demo_mode = selected_mode.demo_enabled
    readonly_mode = _env_flag("SOC_READ_ONLY", False) if read_only is None else read_only
    mode_write_token = (
        os.getenv("DEMO_INGEST_TOKEN") if selected_mode.demo_enabled
        else os.getenv("LIVE_INGEST_TOKEN")
    )
    configured_api_token = api_token if api_token is not None else (mode_write_token or "")
    mode_verifier_token = os.getenv(
        "DEMO_VERIFIER_TOKEN" if selected_mode.demo_enabled else "LIVE_VERIFIER_TOKEN"
    )
    raw_verifier_token = verifier_token if verifier_token is not None else mode_verifier_token
    configured_verifier_token = raw_verifier_token if raw_verifier_token else None
    mode_candidate_token = os.getenv(
        "DEMO_CANDIDATE_WRITE_TOKEN" if selected_mode.demo_enabled else "LIVE_CANDIDATE_WRITE_TOKEN"
    )
    raw_candidate_token = candidate_write_token if candidate_write_token is not None else mode_candidate_token
    configured_candidate_token = raw_candidate_token if raw_candidate_token else None
    mode_read_token = (
        os.getenv("DEMO_READ_TOKEN") if selected_mode.demo_enabled
        else os.getenv("LIVE_READ_TOKEN")
    )
    configured_read_token = (
        read_api_token if read_api_token is not None else (mode_read_token or "")
    )
    public_read_only = _env_flag("SOC_PUBLIC_READ_ONLY", False)
    if seed_fixtures and selected_mode.live_enabled:
        raise RuntimeError("synthetic fixture seeding is forbidden when SOC_MODE=live")

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        try:
            if hasattr(application.state.store, "check"):
                application.state.store.check()
            if application.state.demo_object_store is not None:
                application.state.demo_object_store.check()
            if application.state.seed_demo_fixtures:
                application.state.demo_seed_summary = seed_demo_store(
                    application.state.store,
                    application.state.correlator,
                )
            yield
        finally:
            if application.state.owns_demo_publisher and application.state.demo_publisher is not None:
                application.state.demo_publisher.close()
            if application.state.owns_store and hasattr(application.state.store, "close"):
                application.state.store.close()

    app = FastAPI(
        title="Chain2Wire-SOC Provenance and Dialectical SOC",
        version="0.1.0",
        description=(
            "One shared Chain2Wire SOC engine with strictly isolated interactive DEMO "
            "and production LIVE runtime modes."
        ),
        docs_url=None if readonly_mode else "/docs",
        redoc_url=None if readonly_mode else "/redoc",
        openapi_url=None if readonly_mode else "/openapi.json",
        lifespan=lifespan,
    )
    # Body limits sit inside rate limiting; the privacy logger remains outermost
    # so even an early 413 response receives a request ID and redacted access log.
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=1024 * 1024,
        path_limits={"/api/v1/sbom/analyze": MAX_SBOM_BYTES},
    )
    if enable_write_rate_limit:
        app.add_middleware(WriteRateLimitMiddleware)
    app.add_middleware(SafeRequestLoggingMiddleware)
    configured_database = database_path or os.getenv("SOC_DATABASE_PATH", ":memory:")
    database_url = (
        os.getenv("LIVE_DATABASE_URL") if selected_mode.live_enabled
        else os.getenv("DEMO_DATABASE_URL")
    )
    database_schema = os.getenv(
        "LIVE_DATABASE_SCHEMA" if selected_mode.live_enabled else "DEMO_DATABASE_SCHEMA",
        selected_mode.name,
    )
    if store is not None:
        app.state.store = store
    elif database_url:
        app.state.store = PostgresSocStore(
            database_url,
            tenant=selected_mode.tenant_id,
            schema=database_schema,
        )
    elif selected_mode.live_enabled:
        raise RuntimeError("SOC_DATABASE_URL is required when SOC_MODE=live")
    else:
        # In-memory SQLite is retained only for unit tests and explicitly local
        # CPU development. Compose/demo and live service profiles use PostgreSQL.
        app.state.store = SQLiteSocStore(
            configured_database,
            encryption_key=os.getenv("SOC_DATABASE_ENCRYPTION_KEY"),
            require_encryption=os.getenv("SOC_DATABASE_ENCRYPTION_REQUIRED", "").lower() == "true",
        )

    app.state.owns_store = store is None
    app.state.correlator = ProvenanceCorrelator()
    app.state.engine = SharedSocEngine(app.state.store)
    app.state.runtime_mode = selected_mode
    app.state.mode = selected_mode.name
    app.state.tenant_id = selected_mode.tenant_id
    app.state.read_only = readonly_mode
    app.state.candidate_write_token = configured_candidate_token
    app.state.demo_mode = demo_mode
    app.state.seed_demo_fixtures = seed_fixtures
    app.state.demo_seed_summary = None
    app.state.demo_publisher = demo_publisher
    app.state.demo_object_store = demo_object_store
    app.state.owns_demo_publisher = demo_publisher is None

    if selected_mode.demo_enabled and (demo_publisher is None or demo_object_store is None):
        if os.getenv("DEMO_KAFKA_BOOTSTRAP_SERVERS"):
            settings = SocModeSettings.from_env(selected_mode)
            settings.validate(role="api")
            app.state.demo_publisher = demo_publisher or SocKafkaPublisher(settings)
            app.state.demo_object_store = demo_object_store or S3ObjectStore(settings)
    if selected_mode.live_enabled:
        # No demo routes, simulator publisher, reset token or DEMO bucket are
        # loaded into the LIVE process.
        app.state.demo_publisher = None
        app.state.demo_object_store = None
    metrics = install_http_metrics(
        app,
        service="soc",
        default_enabled=not readonly_mode,
        include_outbox=False,
    )

    auth_mode = os.getenv("SOC_AUTH_MODE", "static").strip().lower()
    if auth_mode not in {"static", "jwt"}:
        raise RuntimeError("SOC_AUTH_MODE must be static or jwt")

    def require_jwt(
        authorization: str | None,
        *,
        roles: tuple[str, ...],
    ) -> SocPrincipal:
        try:
            return verify_authorization_header(
                authorization,
                tenant_id=app.state.tenant_id,
                allowed_roles=roles,
            )
        except JwtAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    def require_writable(request: Request, authorization: str | None) -> None:
        if app.state.read_only:
            raise HTTPException(
                status_code=405,
                detail="This hosted SOC demo is read-only; mutation endpoints are disabled.",
                headers={"Allow": "GET"},
            )
        if auth_mode == "jwt":
            require_jwt(authorization, roles=("Ingestor", "Analyst"))
            return
        if configured_api_token:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if (
                not authorization
                or not authorization.startswith("Bearer ")
                or not hmac.compare_digest(supplied, configured_api_token)
            ):
                raise HTTPException(status_code=401, detail="valid SOC API bearer token required")
            return
        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail="remote SOC writes are disabled until SOC_API_TOKEN is configured",
            )

    def require_verifier_writable(
        request: Request,
        supplied_verifier_token: str | None,
        authorization: str | None = None,
    ) -> None:
        """Require a credential separate from the general SOC write token.

        If no verifier token is configured, only loopback/local test clients
        may submit verdict records. This preserves CPU-only local development
        while failing closed for remote peers.
        """
        if auth_mode == "jwt":
            require_jwt(authorization, roles=("Analyst",))
            return
        if configured_verifier_token:
            supplied = supplied_verifier_token or ""
            if not supplied or not hmac.compare_digest(
                supplied.encode("utf-8"), configured_verifier_token.encode("utf-8")
            ):
                raise HTTPException(
                    status_code=401,
                    detail="valid dedicated verifier token required",
                )
            return

        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail=(
                    "remote sandbox verdict submission is disabled until "
                    "SOC_VERIFIER_TOKEN is configured"
                ),
            )

    def require_readable(request: Request, authorization: str | None) -> None:
        # Public reads are allowed only for the explicitly configured read-only
        # demonstration. Any non-demo deployment must authenticate private data.
        if app.state.read_only and public_read_only:
            return
        if auth_mode == "jwt":
            require_jwt(authorization, roles=("Read-Only", "Ingestor", "Analyst"))
            return
        if configured_read_token:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if (
                not authorization
                or not authorization.startswith("Bearer ")
                or not hmac.compare_digest(supplied, configured_read_token)
            ):
                raise HTTPException(status_code=401, detail="valid SOC read bearer token required")
            return
        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail="remote SOC reads are disabled until SOC_API_READ_TOKEN is configured",
            )

    def require_candidate_writable(
        request: Request,
        authorization: str | None,
    ) -> None:
        if app.state.read_only:
            raise HTTPException(
                status_code=405,
                detail="static candidate ingestion is disabled in read-only mode",
            )
        if auth_mode == "jwt":
            require_jwt(authorization, roles=("Analyst",))
            return
        expected = app.state.candidate_write_token
        if expected is None:
            # Candidate ingestion has its own least-privilege token. Do not
            # silently reuse SOC_API_TOKEN; without the dedicated token only
            # loopback/local test clients may publish candidates.
            peer = request.client.host if request.client else ""
            if peer not in {"127.0.0.1", "::1", "testclient"}:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "remote static-candidate ingestion is disabled until "
                        "SOC_CANDIDATE_WRITE_TOKEN is configured"
                    ),
                )
            return
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="valid candidate write bearer token required")
        supplied = authorization[7:].strip()
        if not supplied or not hmac.compare_digest(supplied, expected):
            raise HTTPException(status_code=401, detail="valid candidate write bearer token required")

    def require_candidate_readable(
        request: Request,
        authorization: str | None,
    ) -> None:
        # Unlike ordinary health/demo reads, candidate metadata is never
        # exposed to anonymous public-demo traffic.
        if auth_mode == "jwt":
            require_jwt(authorization, roles=("Read-Only", "Analyst"))
            return
        if configured_read_token:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if (
                not authorization
                or not authorization.startswith("Bearer ")
                or not hmac.compare_digest(supplied, configured_read_token)
            ):
                raise HTTPException(
                    status_code=401,
                    detail="valid SOC read bearer token required",
                )
            return
        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail="remote candidate reads are disabled until SOC_API_READ_TOKEN is configured",
            )

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "soc-orchestrator",
            "backend": "postgresql" if isinstance(app.state.store, PostgresSocStore) else "sqlite-test-only",
            "langgraph_available": _langgraph_available(),
            "read_only": app.state.read_only,
            "mode": app.state.mode,
            "tenant_id": app.state.tenant_id,
            "demo_mode": app.state.demo_mode,
            "interactive_demo": app.state.demo_mode and not app.state.read_only,
            "live_mode": app.state.runtime_mode.live_enabled,
            "demo_simulator_available": app.state.demo_publisher is not None and app.state.demo_object_store is not None,
            "seed_summary": app.state.demo_seed_summary,
        }

    @app.post("/api/v1/records")
    def ingest_record(
        record_request: RecordInput,
        request: Request,
        authorization: str | None = Header(default=None),
        verifier_authorization: str | None = Header(
            default=None,
            alias="X-Chain2Wire-Verifier-Token",
        ),
    ) -> dict[str, Any]:
        if record_request.record_type == "code_static_candidate":
            raise HTTPException(
                status_code=403,
                detail=(
                    "static candidates must use the dedicated "
                    "/api/v1/code-candidates/batch route"
                ),
            )
        require_writable(request, authorization)
        if record_request.record_type == "sandbox_verdict":
            require_verifier_writable(request, verifier_authorization, authorization)
        try:
            record = parse_soc_record(record_request.record_type, record_request.payload)
            inserted = app.state.store.add_record(
                record_request.record_type,
                record,
                idempotency_payload=record_request.payload,
            )
            metrics.record_soc_record(
                record_request.record_type,
                "inserted" if inserted else "duplicate",
            )
        except RecordConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except (ValidationError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "record_id": get_record_id(record),
            "record_type": get_record_type(record),
            "scenario_id": get_scenario_id(record),
            "duplicate": not inserted,
        }

    @app.post("/api/v1/code-candidates/batch")
    def ingest_code_candidate_batch(
        batch: CodeStaticCandidateBatchInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Atomically store static parser/rule candidates as context-only evidence."""
        require_candidate_writable(request, authorization)
        try:
            prepared = [
                (
                    "code_static_candidate",
                    parse_soc_record("code_static_candidate", payload),
                    payload,
                )
                for payload in batch.candidates
            ]
            inserted, duplicates = app.state.store.add_records_atomic(prepared)
            for _ in range(inserted):
                metrics.record_soc_record("code_static_candidate", "inserted")
            for _ in range(duplicates):
                metrics.record_soc_record("code_static_candidate", "duplicate")
        except RecordConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except (ValidationError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "record_type": "code_static_candidate",
            "inserted": inserted,
            "duplicates": duplicates,
            "total": len(batch.candidates),
            "alerts_created": 0,
            "candidate_status": "static_candidate_not_a_verdict",
        }

    @app.get("/api/v1/code-candidates")
    def list_code_candidates(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> dict[str, Any]:
        """Return a bounded, source-snippet-free static-candidate evidence view."""
        require_candidate_readable(request, authorization)
        try:
            records = app.state.store.records_by_type("code_static_candidate", limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "record_type": "code_static_candidate",
            "record_count": len(records),
            "records": [summarize_record(record) for record in records],
            "candidate_status": "static_candidate_not_a_verdict",
            "alerts_created": 0,
        }

    @app.post("/api/v1/incidents/correlate")
    def correlate(
        correlate_request: CorrelateRequest,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_writable(request, authorization)
        try:
            result = app.state.engine.analyze_scenario(correlate_request.scenario_id)
            return result["incident"]
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/v1/incidents/{incident_id}/triage")
    def triage(
        incident_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_writable(request, authorization)
        try:
            return app.state.engine.triage(incident_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="incident not found") from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/v1/incidents")
    def list_incidents(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        require_readable(request, authorization)
        try:
            incidents = app.state.store.list_incidents(limit=limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result = []
        for incident in incidents:
            item = incident.model_dump(mode="json")
            decision = app.state.store.get_decision(incident.incident_id)
            item["decision"] = decision.model_dump(mode="json") if decision else None
            result.append(item)
        return result

    @app.get("/api/v1/incidents/{incident_id}")
    def get_incident(
        incident_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_readable(request, authorization)
        incident = app.state.store.get_incident(incident_id)
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        records = app.state.store.records_by_ids(incident.record_ids)
        decision = app.state.store.get_decision(incident_id)
        return {
            "incident": incident.model_dump(mode="json"),
            "decision": decision.model_dump(mode="json") if decision else None,
            "records": [summarize_record(record) for record in records],
        }

    @app.get("/api/v1/telemetry/sigma-matches")
    def list_sigma_rule_matches(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        require_readable(request, authorization)
        try:
            records = app.state.store.records_by_type("sigma_rule_match", limit=limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [summarize_record(record) for record in records]

    @app.get("/api/v1/telemetry/events")
    def list_security_telemetry(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        require_readable(request, authorization)
        try:
            records = app.state.store.records_by_type("security_telemetry", limit=limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [summarize_record(record) for record in records]

    @app.get("/api/v1/threat-intel/kev")
    def search_cisa_kev(
        request: Request,
        authorization: str | None = Header(default=None),
        q: str | None = None,
        cve_id: str | None = None,
        ransomware_campaign: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Search the last successfully imported CISA KEV snapshot; context only."""
        require_readable(request, authorization)
        try:
            entries = app.state.store.search_kev(
                query=q,
                cve_id=cve_id,
                ransomware_campaign=ransomware_campaign,
                limit=limit,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "catalog": app.state.store.kev_feed_status(),
            "entries": entries,
            "context_only": True,
            "notice": (
                "A KEV catalog entry documents known exploitation of a CVE. "
                "It does not prove that a particular asset is affected or compromised."
            ),
        }

    @app.get("/api/v1/threat-intel/kev/{cve_id}")
    def get_cisa_kev_entry(
        cve_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Look up one CVE in the locally imported CISA catalog."""
        require_readable(request, authorization)
        normalized = cve_id.strip().upper()
        if not re.fullmatch(r"CVE-[0-9]{4}-[0-9]{4,19}", normalized):
            raise HTTPException(status_code=422, detail="cve_id must use CVE-YYYY-NNNN format")
        entries = app.state.store.search_kev(cve_id=normalized, limit=1)
        if not entries:
            raise HTTPException(
                status_code=404,
                detail="CVE is not present in the imported CISA KEV snapshot",
            )
        return {
            "catalog": app.state.store.kev_feed_status(),
            "entry": entries[0],
            "context_only": True,
        }

    @app.post("/api/v1/sbom/analyze")
    async def analyze_sbom(
        request: Request,
        authorization: str | None = Header(default=None),
        x_sbom_format: str = Header(default="auto"),
        x_allow_external_osv: str = Header(default="false"),
    ) -> dict[str, Any]:
        """Parse an SBOM in memory; contact OSV only after explicit opt-in."""
        require_writable(request, authorization)
        body = bytearray()

        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_SBOM_BYTES:
                raise HTTPException(status_code=413, detail="SBOM upload exceeds the 2 MiB limit")
        try:
            parsed = parse_sbom(bytes(body), source_format=x_sbom_format)
        except SbomError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        allow_external = x_allow_external_osv.strip().casefold() == "true"
        if x_allow_external_osv.strip().casefold() not in {"true", "false"}:
            raise HTTPException(
                status_code=400,
                detail="X-Allow-External-OSV must be explicitly true or false",
            )
        if not allow_external:
            return _attach_local_malicious_package_context(
                build_unscanned_report(parsed),
                app.state.store,
            )

        try:
            result = query_osv(parsed["packages"])
        except OsvLookupError as exc:
            # Fail closed: an incomplete external lookup must not look like a clean SBOM.
            raise HTTPException(
                status_code=502,
                detail="Public OSV lookup failed; no clean assessment was produced. " + str(exc),
            ) from exc

        catalog_status = app.state.store.kev_feed_status()
        def lookup_kev(cve_id: str) -> dict[str, Any] | None:
            matches = app.state.store.search_kev(cve_id=cve_id, limit=1)
            return matches[0] if matches else None

        result = match_kev_context(
            result,
            lookup_kev,
            kev_available=bool(catalog_status.get("imported")),
        )
        report = {
            "format": parsed["format"],
            "document_sha256": parsed["document_sha256"],
            "component_count": parsed["component_count"],
            "package_count": parsed["package_count"],
            "warnings": parsed["warnings"],
            "warnings_truncated": parsed["warnings_truncated"],
            "external_lookup": "osv_completed",
            "source": result["source"],
            "query_count": result["query_count"],
            "vulnerability_count": result["vulnerability_count"],
            "kev_match_count": result["kev_match_count"],
            "kev_catalog_checked": result["kev_catalog_checked"],
            "packages": result["packages"],
            "context_only": True,
            "persistence": "not_stored",
        }
        return _attach_local_malicious_package_context(report, app.state.store)

    @app.get("/api/v1/provenance/graph")
    def get_provenance_graph(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 1000,
        scenario_id: str | None = None,
        record_type: str | None = None,
    ) -> dict[str, Any]:
        """Return a bounded bipartite graph across all stored records."""
        require_readable(request, authorization)
        if scenario_id is not None and (
            not scenario_id.strip() or len(scenario_id) > 128
            or any(ord(character) < 32 or ord(character) == 127 for character in scenario_id)
        ):
            raise HTTPException(status_code=422, detail="scenario_id must be 1–128 printable characters")
        if record_type is not None and record_type not in {
            "pull_request", "build_scenario", "zeek_connection", "code_alert",
            "flow_alert", "code_static_candidate", "flow_drift_observation", "security_telemetry", "sigma_rule_match", "sandbox_verdict",
        }:
            raise HTTPException(status_code=422, detail="unsupported record_type filter")
        try:
            records, truncated = app.state.store.records_for_graph(
                limit=limit,
                scenario_id=scenario_id,
                record_type=record_type,
            )
            return build_evidence_graph(records, truncated=truncated)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/v1/telemetry/search")
    def search_security_telemetry(
        request: Request,
        authorization: str | None = Header(default=None),
        q: str | None = None,
        category: str | None = None,
        outcome: str | None = None,
        severity_min: int | None = None,
        severity_max: int | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Search persisted normalized telemetry with filters applied in SQLite."""
        require_readable(request, authorization)
        try:
            records, total = app.state.store.search_security_telemetry(
                query=q,
                category=category,
                outcome=outcome,
                severity_min=severity_min,
                severity_max=severity_max,
                start_time=start_time,
                end_time=end_time,
                limit=limit,
                offset=offset,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        items = [summarize_record(record) for record in records]
        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + len(items) < total,
            "filters_applied": {
                "q": q,
                "category": category,
                "outcome": outcome,
                "severity_min": severity_min,
                "severity_max": severity_max,
                "start_time": start_time,
                "end_time": end_time,
            },
        }

    @app.get("/api/v1/telemetry/flow-drift")
    def list_flow_drift_observations(
        request: Request,
        authorization: str | None = Header(default=None),
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Expose non-alert flow drift context without creating incidents."""
        require_readable(request, authorization)
        try:
            records = app.state.store.records_by_type(
                "flow_drift_observation",
                limit=limit,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [summarize_record(record) for record in records]

    @app.get("/api/v1/incidents/{incident_id}/sarif")
    def get_sarif(
        incident_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        require_readable(request, authorization)
        incident = app.state.store.get_incident(incident_id)
        decision = app.state.store.get_decision(incident_id)
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        if decision is None:
            raise HTTPException(status_code=409, detail="incident has not been triaged")
        records = app.state.store.records_by_ids(incident.record_ids)
        return JSONResponse(
            content=build_sarif(incident, decision, records),
            media_type="application/sarif+json",
        )



    def require_demo_mode() -> None:
        if not app.state.runtime_mode.demo_enabled:
            raise HTTPException(
                status_code=404,
                detail="interactive demo routes do not exist when SOC_MODE=live",
            )

    def require_demo_operator(
        request: Request,
        authorization: str | None,
        *,
        reset: bool = False,
    ) -> None:
        require_demo_mode()
        settings_token = (
            os.getenv("DEMO_RESET_TOKEN") if reset else os.getenv("DEMO_OPERATOR_TOKEN")
        )
        expected = settings_token or ""
        if auth_mode == "jwt":
            require_jwt(
                authorization,
                roles=("Admin",) if reset else ("Analyst",),
            )
            return
        if expected:
            supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
            if (
                not authorization
                or not authorization.startswith("Bearer ")
                or not hmac.compare_digest(supplied, expected)
            ):
                raise HTTPException(status_code=401, detail="valid dedicated DEMO operator credential required")
            return
        peer = request.client.host if request.client else ""
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail="set DEMO_OPERATOR_TOKEN / DEMO_RESET_TOKEN before exposing the interactive demo",
            )

    @app.get("/api/v1/demo/scenarios")
    def demo_scenarios(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_demo_mode()
        require_readable(request, authorization)
        return {
            "mode": "demo",
            "tenant_id": "DEMO",
            "scenarios": list_demo_scenarios(),
            "simulation_policy": {
                "payload_execution": False,
                "external_network_activity": False,
                "soar_mode": "DRY_RUN",
            },
        }

    @app.post("/api/v1/demo/scenarios/{scenario_key}/run", status_code=202)
    def trigger_demo_scenario(
        scenario_key: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_demo_operator(request, authorization)
        if app.state.read_only:
            raise HTTPException(status_code=405, detail="interactive demo mutations are disabled in read-only mode")
        if app.state.demo_publisher is None or app.state.demo_object_store is None:
            raise HTTPException(status_code=503, detail="DEMO Kafka or evidence bucket is not configured")
        if not isinstance(app.state.store, PostgresSocStore):
            raise HTTPException(status_code=503, detail="interactive DEMO requires its isolated PostgreSQL schema")
        if scenario_key not in SCENARIOS:
            raise HTTPException(status_code=404, detail="unknown interactive demo scenario")

        run_id = new_run_id()
        scenario = build_demo_scenario(scenario_key, run_id)
        epoch = app.state.store.get_demo_epoch()
        app.state.store.create_demo_run(
            run_id, scenario["scenario_id"], scenario_key, epoch=epoch
        )
        app.state.store.record_demo_event(
            run_id,
            stage="simulator",
            status="QUEUED",
            payload={
                "scenario": scenario_key,
                "title": SCENARIOS[scenario_key]["title"],
                "attack_tags": scenario["attack_tags"],
                "record_count": len(scenario["records"]),
            },
        )

        accepted: list[str] = []
        try:
            total = len(scenario["records"])
            for sequence, item in enumerate(scenario["records"]):
                record_type = item["record_type"]
                payload = item["payload"]
                typed = parse_soc_record(record_type, payload)
                record_id = get_record_id(typed)
                body = (
                    __import__("json").dumps(
                        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    ).encode("utf-8")
                )
                raw = app.state.demo_object_store.put_evidence(
                    body, content_type="application/json"
                )
                envelope = {
                    "mode": "demo",
                    "tenant_id": "DEMO",
                    "record_type": record_type,
                    "event_id": record_id,
                    "payload": payload,
                    "raw_object": {
                        "bucket": raw.bucket,
                        "key": raw.key,
                        "sha256": raw.sha256,
                        "size_bytes": raw.size_bytes,
                    },
                    "run_id": run_id,
                    "scenario_id": scenario["scenario_id"],
                    "demo_epoch": epoch,
                    "sequence": sequence,
                    "total_records": total,
                    "attack_tags": scenario["attack_tags"],
                }
                app.state.demo_publisher.publish(record_id, envelope)
                accepted.append(record_id)
        except Exception as exc:
            app.state.store.update_demo_run(
                run_id,
                status="FAILED",
                result={
                    "accepted_records": len(accepted),
                    "error_class": type(exc).__name__,
                    "attack_tags": scenario["attack_tags"],
                },
            )
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "DEMO scenario publication failed; run is marked failed",
                    "run_id": run_id,
                    "accepted_records": len(accepted),
                    "error_class": type(exc).__name__,
                },
            ) from exc

        app.state.store.record_demo_event(
            run_id,
            stage="broker",
            status="PUBLISHED",
            payload={"topic": os.getenv("DEMO_KAFKA_TOPIC", "chain2wire.demo.events.v1"), "record_ids": accepted},
        )
        return {
            "mode": "demo",
            "tenant_id": "DEMO",
            "run_id": run_id,
            "scenario_id": scenario["scenario_id"],
            "scenario": scenario_key,
            "status": "QUEUED",
            "accepted_records": len(accepted),
            "record_ids": accepted,
            "attack_tags": scenario["attack_tags"],
            "soar": {"mode": "DRY_RUN", "execution_performed": False},
        }

    @app.get("/api/v1/demo/runs/{run_id}")
    def get_demo_run(
        run_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_demo_mode()
        require_readable(request, authorization)
        if not isinstance(app.state.store, PostgresSocStore):
            raise HTTPException(status_code=503, detail="DEMO run state requires PostgreSQL")
        result = app.state.store.get_demo_run(run_id)
        if result is None:
            raise HTTPException(status_code=404, detail="DEMO run not found")
        return {
            "mode": "demo",
            "tenant_id": "DEMO",
            "run": result,
        }

    @app.post("/api/v1/demo/reset")
    def reset_demo_state(
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_demo_operator(request, authorization, reset=True)
        if app.state.read_only:
            raise HTTPException(status_code=405, detail="DEMO reset is disabled in read-only mode")
        if not isinstance(app.state.store, PostgresSocStore) or app.state.demo_object_store is None:
            raise HTTPException(status_code=503, detail="DEMO reset requires PostgreSQL and its isolated evidence bucket")
        summary = app.state.store.reset_demo_state()
        try:
            summary["objects_deleted"] = app.state.demo_object_store.delete_tenant_objects()
        except Exception as exc:
            app.state.store.audit(
                "demo.reset.object_store_error",
                {"error_class": type(exc).__name__, "epoch": summary["new_epoch"]},
                actor="demo_operator",
            )
            raise HTTPException(
                status_code=503,
                detail={
                    "message": "DEMO database reset completed, but object-store cleanup failed",
                    "new_epoch": summary["new_epoch"],
                    "error_class": type(exc).__name__,
                },
            ) from exc
        return {
            "mode": "demo",
            "tenant_id": "DEMO",
            "status": "RESET",
            **summary,
        }

    return app


def _langgraph_available() -> bool:
    try:
        import langgraph.graph  # noqa: F401
    except ImportError:
        return False
    return True


app = create_app()
