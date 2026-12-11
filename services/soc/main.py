"""FastAPI endpoints for CPU/mock provenance correlation and SOC triage."""
from __future__ import annotations

import hmac
import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from services.soc.correlator import ProvenanceCorrelator
from services.observability import install_http_metrics
from services.soc.demo_fixtures import seed_demo_store
from services.soc.models import (
    CorrelateRequest, RecordInput, get_alert_id, get_record_id,
    get_record_type, get_scenario_id, parse_soc_record, summarize_record,
)
from services.soc.sarif import build_sarif
from services.soc.store import RecordConflictError, SQLiteSocStore
from services.soc.triage import run_dialectical_triage


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def create_app(
    store: SQLiteSocStore | None = None,
    database_path: str | None = None,
    *,
    read_only: bool | None = None,
    seed_demo: bool | None = None,
    api_token: str | None = None,
) -> FastAPI:
    demo_mode = _env_flag("SOC_DEMO_MODE", False) if seed_demo is None else seed_demo
    readonly_mode = _env_flag("SOC_READ_ONLY", False) if read_only is None else read_only
    configured_api_token = api_token if api_token is not None else os.getenv("SOC_API_TOKEN")
    if demo_mode and not readonly_mode:
        # A hosted seeded demo must never expose public mutation endpoints.
        readonly_mode = True

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if application.state.demo_mode:
            application.state.demo_seed_summary = seed_demo_store(
                application.state.store,
                application.state.correlator,
            )
        yield

    app = FastAPI(
        title="Chain2Wire-SOC Provenance and Dialectical SOC",
        version="0.1.0",
        description=(
            "Evidence-gated SOC API. Hosted demo mode serves deterministic synthetic "
            "evidence read-only; it is not a production monitoring service."
        ),
        docs_url=None if readonly_mode else "/docs",
        redoc_url=None if readonly_mode else "/redoc",
        openapi_url=None if readonly_mode else "/openapi.json",
        lifespan=lifespan,
    )
    configured_database = database_path or os.getenv(
        "SOC_DATABASE_PATH", ":memory:"
    )
    app.state.store = store or SQLiteSocStore(
        configured_database,
        encryption_key=os.getenv("SOC_DATABASE_ENCRYPTION_KEY"),
        require_encryption=os.getenv("SOC_DATABASE_ENCRYPTION_REQUIRED", "").lower() == "true",
    )
    app.state.correlator = ProvenanceCorrelator()
    app.state.read_only = readonly_mode
    app.state.demo_mode = demo_mode
    app.state.demo_seed_summary = None
    metrics = install_http_metrics(
        app,
        service="soc",
        default_enabled=not readonly_mode,
    )

    def require_writable(request: Request, authorization: str | None) -> None:
        if app.state.read_only:
            raise HTTPException(
                status_code=405,
                detail="This hosted SOC demo is read-only; mutation endpoints are disabled.",
                headers={"Allow": "GET"},
            )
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

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "soc-orchestrator",
            "backend": "sqlite",
            "langgraph_available": _langgraph_available(),
            "read_only": app.state.read_only,
            "demo_mode": app.state.demo_mode,
            "seed_summary": app.state.demo_seed_summary,
        }

    @app.post("/api/v1/records")
    def ingest_record(
        record_request: RecordInput,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_writable(request, authorization)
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

    @app.post("/api/v1/incidents/correlate")
    def correlate(
        correlate_request: CorrelateRequest,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_writable(request, authorization)
        records = app.state.store.records_for_scenario(correlate_request.scenario_id)
        try:
            incident = app.state.correlator.correlate(records, correlate_request.scenario_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        app.state.store.save_incident(incident)
        return incident.model_dump(mode="json")

    @app.post("/api/v1/incidents/{incident_id}/triage")
    def triage(
        incident_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_writable(request, authorization)
        incident = app.state.store.get_incident(incident_id)
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        records = app.state.store.records_by_ids(incident.record_ids)
        if not records:
            raise HTTPException(status_code=409, detail="incident evidence is unavailable")
        try:
            decision = run_dialectical_triage(incident, records)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        app.state.store.save_decision(decision)
        return decision.model_dump(mode="json")

    @app.get("/api/v1/incidents")
    def list_incidents(limit: int = 100) -> list[dict[str, Any]]:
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
    def get_incident(incident_id: str) -> dict[str, Any]:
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

    @app.get("/api/v1/telemetry/events")
    def list_security_telemetry(limit: int = 100) -> list[dict[str, Any]]:
        try:
            records = app.state.store.records_by_type("security_telemetry", limit=limit)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [summarize_record(record) for record in records]

    @app.get("/api/v1/threat-intel/kev")
    def search_cisa_kev(
        q: str | None = None,
        cve_id: str | None = None,
        ransomware_campaign: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Search the last successfully imported CISA KEV snapshot; context only."""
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
    def get_cisa_kev_entry(cve_id: str) -> dict[str, Any]:
        """Look up one CVE in the locally imported CISA catalog."""
        normalized = cve_id.strip().upper()
        if not __import__("re").fullmatch(r"CVE-[0-9]{4}-[0-9]{4,19}", normalized):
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

    @app.get("/api/v1/telemetry/flow-drift")
    def list_flow_drift_observations(limit: int = 100) -> list[dict[str, Any]]:
        """Expose non-alert flow drift context without creating incidents."""
        try:
            records = app.state.store.records_by_type(
                "flow_drift_observation",
                limit=limit,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return [summarize_record(record) for record in records]

    @app.get("/api/v1/incidents/{incident_id}/sarif")
    def get_sarif(incident_id: str) -> JSONResponse:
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

    return app


def _langgraph_available() -> bool:
    try:
        import langgraph.graph  # noqa: F401
    except ImportError:
        return False
    return True


app = create_app()
