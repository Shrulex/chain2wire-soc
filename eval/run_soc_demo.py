"""Run a deterministic, metadata-only SOC end-to-end demonstration.

This exercises the real FastAPI record, correlation, triage, incident-detail and
SARIF endpoints with synthetic records. It never executes packages, captures
traffic, starts Docker/Foundry, or claims real detector/sandbox performance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore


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
        "timestamp": FIXED_TIMESTAMP,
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


def run_demo(output_dir: str | Path | None = None) -> dict[str, Any]:
    """Exercise the production SOC API functions in-process using in-memory SQLite."""
    app = create_app(store=SQLiteSocStore(":memory:"))
    report: dict[str, Any] = {
        "demo_version": DEMO_VERSION,
        "mode": "synthetic metadata-only",
        "runtime": "FastAPI TestClient with in-memory SQLite",
        "safety_boundary": (
            "No package hooks, malware, subprocesses, packet capture, network traffic, "
            "Docker containers, Foundry tests, or external services are executed."
        ),
        "not_a_performance_claim": True,
        "scenarios": [],
    }
    sarif_files: dict[str, dict[str, Any]] = {}

    with TestClient(app) as client:
        for scenario in _scenarios():
            scenario_id = scenario["scenario_id"]
            records = scenario["records"]
            if not records:
                actual = "NO_ALERT"
                report["scenarios"].append({
                    "scenario_id": scenario_id,
                    "description": scenario["description"],
                    "expected": scenario["expected"],
                    "actual": actual,
                    "passed": actual == scenario["expected"],
                    "records_ingested": 0,
                    "correlation_edges": 0,
                    "incident_id": None,
                    "sarif_file": None,
                })
                continue

            for item in records:
                response = client.post(
                    "/api/v1/records",
                    json={
                        "record_type": item["record_type"],
                        "payload": item["payload"],
                    },
                )
                if response.status_code != 200:
                    raise RuntimeError(
                        f"record ingestion failed for {scenario_id}: "
                        f"{response.status_code} {response.text}"
                    )

            correlated = client.post(
                "/api/v1/incidents/correlate",
                json={"scenario_id": scenario_id},
            )
            if correlated.status_code != 200:
                raise RuntimeError(
                    f"correlation failed for {scenario_id}: "
                    f"{correlated.status_code} {correlated.text}"
                )
            incident = correlated.json()
            incident_id = incident["incident_id"]

            triaged = client.post(f"/api/v1/incidents/{incident_id}/triage")
            if triaged.status_code != 200:
                raise RuntimeError(
                    f"triage failed for {scenario_id}: "
                    f"{triaged.status_code} {triaged.text}"
                )
            decision = triaged.json()
            actual = decision["final_verdict"]

            detail = client.get(f"/api/v1/incidents/{incident_id}")
            if detail.status_code != 200:
                raise RuntimeError(f"incident detail failed for {scenario_id}")
            if detail.json()["decision"]["final_verdict"] != actual:
                raise RuntimeError(f"saved decision mismatch for {scenario_id}")

            sarif_response = client.get(
                f"/api/v1/incidents/{incident_id}/sarif"
            )
            if sarif_response.status_code != 200:
                raise RuntimeError(f"SARIF export failed for {scenario_id}")
            sarif = sarif_response.json()
            if sarif.get("version") != "2.1.0":
                raise RuntimeError(f"invalid SARIF version for {scenario_id}")
            sarif_name = f"{scenario_id}.sarif.json"
            sarif_bytes = (
                json.dumps(sarif, indent=2, sort_keys=True, allow_nan=False) + "\n"
            ).encode("utf-8")
            sarif_files[sarif_name] = sarif
            report["scenarios"].append({
                "scenario_id": scenario_id,
                "description": scenario["description"],
                "expected": scenario["expected"],
                "actual": actual,
                "passed": actual == scenario["expected"],
                "records_ingested": len(records),
                "correlation_edges": len(incident["edges"]),
                "incident_id": incident_id,
                "sarif_file": sarif_name,
                "sarif_sha256": hashlib.sha256(sarif_bytes).hexdigest(),
            })

    report["scenario_count"] = len(report["scenarios"])
    report["passed_scenarios"] = sum(
        item["passed"] for item in report["scenarios"]
    )
    report["failed_scenarios"] = report["scenario_count"] - report["passed_scenarios"]
    report["all_passed"] = report["failed_scenarios"] == 0

    if output_dir is not None:
        destination = Path(output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        for name, sarif in sarif_files.items():
            (destination / name).write_text(
                json.dumps(sarif, indent=2, sort_keys=True, allow_nan=False) + "\n",
                encoding="utf-8",
            )
        (destination / "summary.json").write_text(
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )

    if not report["all_passed"]:
        failures = [
            f"{item['scenario_id']}: expected {item['expected']}, got {item['actual']}"
            for item in report["scenarios"] if not item["passed"]
        ]
        raise AssertionError("M8 SOC demo policy mismatch: " + "; ".join(failures))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the synthetic, metadata-only Chain2Wire SOC end-to-end demo."
    )
    parser.add_argument(
        "--output-dir",
        default="artifacts/demo/m8",
        help="Directory for summary.json and per-incident SARIF files.",
    )
    args = parser.parse_args()
    result = run_demo(args.output_dir)
    print(json.dumps({
        "demo_version": result["demo_version"],
        "scenario_count": result["scenario_count"],
        "passed_scenarios": result["passed_scenarios"],
        "failed_scenarios": result["failed_scenarios"],
        "output_dir": str(Path(args.output_dir)),
    }, indent=2))


if __name__ == "__main__":
    main()
