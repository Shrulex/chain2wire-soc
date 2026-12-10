"""Deterministic synthetic fixture data for local and hosted SOC demonstrations.

All IPs are documentation-only addresses. No packages, subprocesses, packet
captures, or external services are executed by these fixtures.
"""
from __future__ import annotations

from typing import Any

from services.soc.models import parse_soc_record
from services.soc.triage import run_dialectical_triage


DEMO_VERSION = "m8-soc-orchestrator-v1"
FIXED_TIMESTAMP = "2026-12-09T00:00:00Z"
COMMIT_SHA = "a" * 40
DOCUMENTATION_IP = "198.51.100.44"


def _code_alert(scenario_id: str, score: float = 0.91) -> dict[str, Any]:
    return {
        "event_id": f"{scenario_id}-code-event",
        "alert_id": f"{scenario_id}-code-alert",
        "scenario_id": scenario_id,
        "timestamp": FIXED_TIMESTAMP,
        "pr_id": f"{scenario_id}-pr",
        "commit_sha": COMMIT_SHA,
        "build_id": f"{scenario_id}-build",
        "container_id": f"{scenario_id}-container",
        "source": "npm_pkg",
        "repository": "chain2wire-fixtures/synthetic-package",
        "file_path": "package/index.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": score,
        "sliced_code": "exec(synthetic_input); // illustrative fixture; never executed",
        "evidence_refs": [f"fixture://{scenario_id}/code"],
    }


def _flow_alert(scenario_id: str, score: float = 0.89) -> dict[str, Any]:
    return {
        "event_id": f"{scenario_id}-flow-event",
        "alert_id": f"{scenario_id}-flow-alert",
        "scenario_id": scenario_id,
        "timestamp": FIXED_TIMESTAMP,
        "pr_id": f"{scenario_id}-pr",
        "commit_sha": COMMIT_SHA,
        "build_id": f"{scenario_id}-build",
        "container_id": f"{scenario_id}-container",
        "source": "wire_flow",
        "src_ip": "192.0.2.44",
        "dst_ip": DOCUMENTATION_IP,
        "dst_port": 443,
        "transport_protocol": "tcp",
        "application_protocol": "doh",
        "anomaly_score": score,
        "model_version": "synthetic-fixture-not-a-trained-model",
        "flow_feature_ref": f"fixture://{scenario_id}/flow-features",
        "evidence_refs": [f"fixture://{scenario_id}/flow"],
    }


def _sandbox_verdict(
    scenario_id: str,
    verdict: str,
    *,
    linked: bool = True,
    verdict_suffix: str | None = None,
) -> dict[str, Any]:
    exploit = verdict == "PASS_EXPLOIT"
    timed_out = verdict == "TIMEOUT"
    return {
        "verdict_id": f"{scenario_id}-sandbox-{verdict.lower()}-{verdict_suffix or '1'}",
        "event_id": (
            f"{scenario_id}-flow-event" if linked else f"{scenario_id}-unrelated-event"
        ),
        "alert_id": (
            f"{scenario_id}-flow-alert" if linked else f"{scenario_id}-unrelated-alert"
        ),
        "scenario_id": scenario_id,
        "sandbox_type": "synthetic-verdict-fixture",
        "verdict": verdict,
        "harness_version": "metadata-only-demo-v1",
        "exit_code": 0 if verdict in {"PASS_EXPLOIT", "NO_EXPLOIT"} else None,
        "timed_out": timed_out,
        "execution_ms": 100 if timed_out else 15,
        "attempted_connections": [f"{DOCUMENTATION_IP}:443"] if exploit else [],
        "successful_connections": [f"{DOCUMENTATION_IP}:443"] if exploit else [],
        "transferred_bytes": 48 if exploit else 0,
        "syscalls_observed": ["connect", "sendto"] if exploit else [],
        "evidence_refs": [f"fixture://{scenario_id}/sandbox/{verdict.lower()}"],
        "error_summary": "Synthetic timeout marker; no process was run." if timed_out else None,
    }


def _scenarios() -> list[dict[str, Any]]:
    def record(record_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"record_type": record_type, "payload": payload}

    sid = "m8-benign-no-alert"
    scenarios = [{
        "scenario_id": sid,
        "description": "Benign control; no detector alert is emitted.",
        "expected": "NO_ALERT",
        "records": [],
    }]

    sid = "m8-code-only"
    scenarios.append({
        "scenario_id": sid,
        "description": "A code-only candidate has no runtime corroboration or verifier result.",
        "expected": "NEEDS_HUMAN",
        "records": [record("code_alert", _code_alert(sid))],
    })

    sid = "m8-network-only"
    scenarios.append({
        "scenario_id": sid,
        "description": "A network-only encrypted-flow candidate has no code provenance.",
        "expected": "NEEDS_HUMAN",
        "records": [record("flow_alert", _flow_alert(sid))],
    })

    sid = "m8-linked-positive-verification"
    scenarios.append({
        "scenario_id": sid,
        "description": "Code and flow share explicit provenance; a positive verifier is linked to the flow alert.",
        "expected": "ESCALATE_BLOCK",
        "records": [
            record("code_alert", _code_alert(sid)),
            record("flow_alert", _flow_alert(sid)),
            record("sandbox_verdict", _sandbox_verdict(sid, "PASS_EXPLOIT")),
        ],
    })

    sid = "m8-low-score-linked-no-exploit"
    scenarios.append({
        "scenario_id": sid,
        "description": "Low detector scores plus an explicitly linked NO_EXPLOIT result.",
        "expected": "DISMISS_FP",
        "records": [
            record("code_alert", _code_alert(sid, 0.20)),
            record("flow_alert", _flow_alert(sid, 0.25)),
            record("sandbox_verdict", _sandbox_verdict(sid, "NO_EXPLOIT")),
        ],
    })

    sid = "m8-cross-layer-timeout"
    scenarios.append({
        "scenario_id": sid,
        "description": "A linked timeout remains non-benign and requires human review.",
        "expected": "NEEDS_HUMAN",
        "records": [
            record("code_alert", _code_alert(sid)),
            record("flow_alert", _flow_alert(sid)),
            record("sandbox_verdict", _sandbox_verdict(sid, "TIMEOUT")),
        ],
    })

    sid = "m8-orphan-positive-verifier"
    scenarios.append({
        "scenario_id": sid,
        "description": "A positive verifier that is not linked to the alert chain cannot escalate it.",
        "expected": "NEEDS_HUMAN",
        "records": [
            record("code_alert", _code_alert(sid)),
            record("flow_alert", _flow_alert(sid)),
            record("sandbox_verdict", _sandbox_verdict(sid, "PASS_EXPLOIT", linked=False)),
        ],
    })

    sid = "m8-contradictory-verdicts"
    scenarios.append({
        "scenario_id": sid,
        "description": "Conflicting linked PASS_EXPLOIT and NO_EXPLOIT results require human review.",
        "expected": "NEEDS_HUMAN",
        "records": [
            record("code_alert", _code_alert(sid)),
            record("flow_alert", _flow_alert(sid)),
            record("sandbox_verdict", _sandbox_verdict(sid, "PASS_EXPLOIT")),
            record("sandbox_verdict", _sandbox_verdict(
                sid, "NO_EXPLOIT", verdict_suffix="2"
            )),
        ],
    })
    return scenarios




def seed_demo_store(store: Any, correlator: Any) -> dict[str, int | str]:
    """Seed the current SOC store with deterministic synthetic M8 incidents."""
    inserted_records = 0
    incident_count = 0

    for scenario in _scenarios():
        scenario_id = scenario["scenario_id"]
        scenario_records = scenario["records"]
        for item in scenario_records:
            typed = parse_soc_record(item["record_type"], item["payload"])
            inserted = store.add_record(
                item["record_type"],
                typed,
                idempotency_payload=item["payload"],
            )
            inserted_records += int(inserted)

        if not scenario_records:
            continue

        records = store.records_for_scenario(scenario_id)
        incident = correlator.correlate(records, scenario_id)
        store.save_incident(incident)
        decision = run_dialectical_triage(incident, records)
        if decision.final_verdict != scenario["expected"]:
            raise RuntimeError(
                f"synthetic demo policy mismatch for {scenario_id}: "
                f"expected {scenario['expected']}, got {decision.final_verdict}"
            )
        store.save_decision(decision)
        incident_count += 1

    return {
        "demo_version": DEMO_VERSION,
        "scenario_count": len(_scenarios()),
        "incident_count": incident_count,
        "records_inserted": inserted_records,
    }
