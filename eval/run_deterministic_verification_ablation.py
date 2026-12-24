"""Controlled ablation using actual local Foundry and strace verifier outputs.

The fixture labels are known by construction. Results validate the execution and
correlation mechanism only; they are not public-data detector effectiveness.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
from pathlib import Path
from typing import Any

from services.sandbox.foundry_verifier import FoundryScenario, FoundryVerifier
from services.sandbox.package_verifier import DockerPackageVerifier, PackageFixture
from services.soc.correlator import ProvenanceCorrelator
from shared.schemas import (
    ApplicationProtocol,
    CodeSliceAlert,
    EncryptedFlowAlert,
    LayerSource,
    SandboxVerdict,
    TransportProtocol,
    VerificationVerdict,
)

OUTPUT = Path(os.getenv("CHAIN2WIRE_VERIFICATION_ABLATION_DIR", "artifacts/verification-ablation"))


def binary_metrics(labels: list[bool], predictions: list[bool]) -> dict[str, Any]:
    if len(labels) != len(predictions) or not labels:
        raise ValueError("labels and predictions must be non-empty and aligned")
    tp = sum(y and p for y, p in zip(labels, predictions))
    fp = sum((not y) and p for y, p in zip(labels, predictions))
    fn = sum(y and (not p) for y, p in zip(labels, predictions))
    tn = sum((not y) and (not p) for y, p in zip(labels, predictions))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "samples": len(labels), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
        "accuracy": (tp + tn) / len(labels),
    }


def evaluate_scenarios(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate fixed score/provenance/verifier ablations on the same cases."""
    labels = [bool(row["ground_truth_attack"]) for row in rows]
    score_only, provenance_only, verification_only, combined = [], [], [], []
    for row in rows:
        score = max(float(row["code_score"]), float(row["flow_score"])) >= 0.5
        linked = bool(row["explicit_cross_layer_edge"])
        verified = bool(row["forge_verdict"] == "PASS_EXPLOIT" and row["strace_verdict"] == "PASS_EXPLOIT")
        score_only.append(score)
        provenance_only.append(linked and score)
        verification_only.append(verified)
        combined.append(linked and verified)
    return {
        "score_only": binary_metrics(labels, score_only),
        "provenance_only_plus_score": binary_metrics(labels, provenance_only),
        "deterministic_verification_only": binary_metrics(labels, verification_only),
        "provenance_plus_deterministic_verification": binary_metrics(labels, combined),
        "prediction_rows": [
            {
                "scenario_id": row["scenario_id"],
                "ground_truth_attack": labels[index],
                "score_only": score_only[index],
                "provenance_only_plus_score": provenance_only[index],
                "deterministic_verification_only": verification_only[index],
                "provenance_plus_deterministic_verification": combined[index],
                "explicit_cross_layer_edge": bool(row["explicit_cross_layer_edge"]),
                "forge_verdict": row["forge_verdict"],
                "strace_verdict": row["strace_verdict"],
            }
            for index, row in enumerate(rows)
        ],
    }


def _verdict_text(value: Any) -> str:
    return str(value.value) if hasattr(value, "value") else str(value)

def _require_expected(name: str, result: SandboxVerdict, expected: VerificationVerdict) -> None:
    if result.verdict != expected:
        raise RuntimeError(
            f"{name} returned {_verdict_text(result.verdict)}; expected {expected.value}; "
            f"error={result.error_summary!r}"
        )


def _clone_verdict(
    verdict: SandboxVerdict, *, scenario_id: str, event_id: str, alert_id: str, suffix: str
) -> SandboxVerdict:
    return verdict.model_copy(update={
        "verdict_id": f"{verdict.verdict_id}-{suffix}",
        "scenario_id": scenario_id,
        "event_id": event_id,
        "alert_id": alert_id,
    })


def run() -> dict[str, Any]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    foundry_dir = OUTPUT / "foundry"
    docker_dir = OUTPUT / "docker"
    forge = FoundryVerifier(evidence_dir=foundry_dir)
    docker = DockerPackageVerifier(
        image=os.getenv("CHAIN2WIRE_DOCKER_IMAGE", "chain2wire-sandbox-worker:ci"),
        evidence_dir=docker_dir,
    )

    forge_vulnerable = forge.verify(
        event_id="base-forge-vulnerable", scenario_id="base-forge-vulnerable",
        alert_id="base-forge-vulnerable", scenario=FoundryScenario.VULNERABLE_VAULT,
    )
    forge_patched = forge.verify(
        event_id="base-forge-patched", scenario_id="base-forge-patched",
        alert_id="base-forge-patched", scenario=FoundryScenario.PATCHED_VAULT,
    )
    strace_upload = docker.verify(
        event_id="base-strace-upload", scenario_id="base-strace-upload",
        alert_id="base-strace-upload", fixture=PackageFixture.SINKHOLE_UPLOAD,
    )
    strace_benign = docker.verify(
        event_id="base-strace-benign", scenario_id="base-strace-benign",
        alert_id="base-strace-benign", fixture=PackageFixture.BENIGN,
    )
    _require_expected("Foundry vulnerable fixture", forge_vulnerable, VerificationVerdict.PASS_EXPLOIT)
    _require_expected("Foundry patched fixture", forge_patched, VerificationVerdict.NO_EXPLOIT)
    _require_expected("strace sinkhole upload fixture", strace_upload, VerificationVerdict.PASS_EXPLOIT)
    _require_expected("strace benign fixture", strace_benign, VerificationVerdict.NO_EXPLOIT)

    specifications = [
        ("attack-correlated", True, True, 0.85, 0.82, forge_vulnerable, strace_upload),
        ("attack-provenance-mismatch", True, False, 0.80, 0.80, forge_vulnerable, strace_upload),
        ("benign-correlated", False, True, 0.12, 0.18, forge_patched, strace_benign),
        ("benign-flow-noise", False, False, 0.10, 0.90, forge_patched, strace_benign),
    ]
    rows: list[dict[str, Any]] = []
    for scenario_id, attack, shared_commit, code_score, flow_score, forge_result, strace_result in specifications:
        code_event = f"code-{scenario_id}"
        flow_event = f"flow-{scenario_id}"
        code_alert_id = f"code-alert-{scenario_id}"
        flow_alert_id = f"flow-alert-{scenario_id}"
        code_commit = "a" * 40
        flow_commit = code_commit if shared_commit else "b" * 40
        code = CodeSliceAlert(
            event_id=code_event, alert_id=code_alert_id, scenario_id=scenario_id,
            commit_sha=code_commit, source=LayerSource.SOLIDITY,
            repository="chain2wire/verification-fixtures", file_path="VaultFixtures.sol",
            language="solidity", sink_symbol="Vault.withdraw",
            gnn_score=code_score, sliced_code="withdraw(); // controlled fixture",
            evidence_refs=["fixture://foundry/vault"],
        )
        flow = EncryptedFlowAlert(
            event_id=flow_event, alert_id=flow_alert_id, scenario_id=scenario_id,
            commit_sha=flow_commit, source=LayerSource.WIRE_FLOW,
            transport_protocol=TransportProtocol.QUIC,
            application_protocol=ApplicationProtocol.DOH,
            anomaly_score=flow_score, model_version="controlled-verification-fixture-v1",
            flow_feature_ref=f"fixture://flow/{scenario_id}",
            evidence_refs=[f"fixture://flow/{scenario_id}"],
        )
        forge_evidence = _clone_verdict(
            forge_result, scenario_id=scenario_id, event_id=code_event,
            alert_id=flow_alert_id, suffix="forge",
        )
        strace_evidence = _clone_verdict(
            strace_result, scenario_id=scenario_id, event_id=code_event,
            alert_id=flow_alert_id, suffix="strace",
        )
        incident = ProvenanceCorrelator().correlate(
            [code, flow, forge_evidence, strace_evidence], scenario_id
        )
        linked = any(
            {edge.source_record_type, edge.target_record_type} == {"code_alert", "flow_alert"}
            for edge in incident.edges
        )
        rows.append({
            "scenario_id": scenario_id,
            "ground_truth_attack": attack,
            "code_score": code_score,
            "flow_score": flow_score,
            "explicit_cross_layer_edge": linked,
            "forge_verdict": getattr(forge_evidence.verdict, "value", forge_evidence.verdict),
            "strace_verdict": getattr(strace_evidence.verdict, "value", strace_evidence.verdict),
            "forge_evidence_refs": forge_evidence.evidence_refs,
            "strace_evidence_refs": strace_evidence.evidence_refs,
            "commit_match_expected": shared_commit,
        })

    if [row["explicit_cross_layer_edge"] for row in rows] != [True, False, True, False]:
        raise RuntimeError("provenance correlator did not preserve the predeclared match/mismatch controls")

    result = {
        "experiment": "M4-E2 deterministic verifier x provenance factorial ablation",
        "protocol_version": "1.0.0",
        "python_version": platform.python_version(),
        "labels": "four repository-owned controlled fixtures; labels known by construction",
        "verification_sources": {
            "forge": "actual forge test execution on repository-owned vulnerable and patched vault fixtures",
            "strace": "actual DockerPackageVerifier execution with strace and sinkhole-side byte evidence",
        },
        "verifier_results": {
            "forge_vulnerable": forge_vulnerable.model_dump(mode="json"),
            "forge_patched": forge_patched.model_dump(mode="json"),
            "strace_upload": strace_upload.model_dump(mode="json"),
            "strace_benign": strace_benign.model_dump(mode="json"),
        },
        "ablation": evaluate_scenarios(rows),
        "interpretation_limit": (
            "Mechanism and integration experiment only. Four hand-constructed cases, "
            "reused real verifier outputs, and fixture-derived labels do not establish "
            "general detection accuracy, false-positive reduction, or research-hypothesis validity."
        ),
    }
    report_path = OUTPUT / "verification-ablation.json"
    report_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    result["report_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    result["report_path"] = str(report_path)
    print(json.dumps(result, indent=2, sort_keys=True))
    return result


if __name__ == "__main__":
    run()
