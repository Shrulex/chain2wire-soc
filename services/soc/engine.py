"""Shared tenant-neutral SOC processing engine for DEMO and LIVE modes."""
from __future__ import annotations

from typing import Any

from services.soc.models import get_record_id, get_record_type, parse_soc_record


class SharedSocEngine:
    """The same correlation, evidence graph and I-C-J engine for both modes."""

    def __init__(self, store: Any) -> None:
        from services.soc.correlator import ProvenanceCorrelator
        self.store = store
        self.correlator = ProvenanceCorrelator()

    def ingest(self, record_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        record = parse_soc_record(record_type, payload)
        inserted = self.store.add_record(
            record_type,
            record,
            idempotency_payload=payload,
        )
        result: dict[str, Any] = {
            "record_id": get_record_id(record),
            "record_type": record_type,
            "scenario_id": record.scenario_id,
            "duplicate": not inserted,
            "incident": None,
            "decision": None,
            "graph": None,
        }
        # Context never creates an incident by itself. Once a scenario has
        # an explicit code+flow pair or Sigma match, however, late-arriving
        # telemetry/Zeek/PR/build evidence must refresh the stored incident so
        # analyst context and provenance do not depend on Kafka arrival order.
        # Verifier evidence also re-runs the judge over the complete scenario.
        if record_type in {
            "code_alert", "flow_alert", "sigma_rule_match", "sandbox_verdict",
            "code_static_candidate", "security_telemetry", "zeek_connection",
            "pull_request", "build_scenario", "flow_drift_observation",
        }:
            scenario_records = self.store.records_for_scenario(record.scenario_id)
            types = {get_record_type(item) for item in scenario_records}
            has_code = "code_alert" in types
            has_flow = "flow_alert" in types
            has_sigma = "sigma_rule_match" in types
            has_alert = has_code or has_flow or has_sigma
            if (has_code and has_flow) or has_sigma or (record_type == "sandbox_verdict" and has_alert):
                result.update(self.analyze_scenario(record.scenario_id))
        return result

    def analyze_scenario(self, scenario_id: str) -> dict[str, Any]:
        from services.soc.evidence_graph import build_evidence_graph
        from services.soc.triage import run_dialectical_triage

        records = self.store.records_for_scenario(scenario_id)
        incident = self.correlator.correlate(records, scenario_id)
        # Keep one durable incident identity per investigation scope. Context
        # may arrive after alerts and must enrich the existing case, not create
        # a second incident with a new digest-derived ID.
        lookup = getattr(self.store, "get_incident_by_scenario", None)
        existing = lookup(scenario_id) if callable(lookup) else None
        if existing is not None and existing.incident_id != incident.incident_id:
            incident = incident.model_copy(update={"incident_id": existing.incident_id})
        self.store.save_incident(incident)
        decision = run_dialectical_triage(incident, records)
        self.store.save_decision(decision)
        graph = build_evidence_graph(records)
        return {
            "incident": incident.model_dump(mode="json"),
            "decision": decision.model_dump(mode="json"),
            "graph": graph,
        }

    def triage(self, incident_id: str) -> dict[str, Any]:
        from services.soc.triage import run_dialectical_triage

        incident = self.store.get_incident(incident_id)
        if incident is None:
            raise KeyError("incident not found")
        records = self.store.records_by_ids(incident.record_ids)
        if not records:
            raise ValueError("incident evidence is unavailable")
        decision = run_dialectical_triage(incident, records)
        self.store.save_decision(decision)
        return decision.model_dump(mode="json")

