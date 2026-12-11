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


from services.soc.demo_fixtures import DEMO_VERSION, _scenarios

def run_demo(output_dir: str | Path | None = None) -> dict[str, Any]:
    """Exercise the production SOC API functions in-process using in-memory SQLite."""
    # This in-process acceptance harness sends a finite batch of requests much
    # faster than a real client. Keep production rate limiting enabled by
    # default; disable it only for this deterministic internal harness.
    app = create_app(
        store=SQLiteSocStore(":memory:"),
        enable_write_rate_limit=False,
    )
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
            has_alert_candidate = any(
                item["record_type"] in {"code_alert", "flow_alert"}
                for item in records
            )
            if not has_alert_candidate:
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
                            f"context ingestion failed for {scenario_id}: "
                            f"{response.status_code} {response.text}"
                        )
                actual = "NO_ALERT"
                report["scenarios"].append({
                    "scenario_id": scenario_id,
                    "description": scenario["description"],
                    "expected": scenario["expected"],
                    "actual": actual,
                    "passed": actual == scenario["expected"],
                    "records_ingested": len(records),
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
