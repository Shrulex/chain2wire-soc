"""Reproducible CPU-only synthetic ablations for M5 provenance/triage and M3 gated TTA."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
from pathlib import Path
from typing import Any

from shared.schemas import (
    ApplicationProtocol, CodeSliceAlert, EncryptedFlowAlert,
    SandboxVerdict, TransportProtocol, VerificationVerdict,
)
from services.soc.correlator import ProvenanceCorrelator
from services.soc.triage import run_dialectical_triage
from services.wire_ml.tta import GatedFeatureAdapter

RUNNER_VERSION = "m6-synthetic-ablation-runner-0.2.0"
DEFAULT_FIXTURE = Path(__file__).parent / "fixtures" / "m6_soc_scenarios.json"
DISPOSITIONS = ("ESCALATE_BLOCK", "DISMISS_FP", "NEEDS_HUMAN")


def _build_records(row: dict[str, Any]):
    scenario_id = row["scenario_id"]
    code_commit = "a" * 40 if row["shared_commit"] else "b" * 40
    flow_commit = "a" * 40 if row["shared_commit"] else "c" * 40
    code = CodeSliceAlert(
        event_id=f"code-event-{scenario_id}",
        alert_id=f"code-alert-{scenario_id}",
        scenario_id=scenario_id,
        commit_sha=code_commit,
        source="npm_pkg",
        repository="synthetic/fixture",
        file_path="package/index.js",
        language="javascript",
        sink_symbol="child_process.exec",
        gnn_score=float(row["code_score"]),
        sliced_code="exec(synthetic_untrusted_value)",
        evidence_refs=[f"fixture://{scenario_id}/code"],
    )
    flow = EncryptedFlowAlert(
        event_id=f"flow-event-{scenario_id}",
        alert_id=f"flow-alert-{scenario_id}",
        scenario_id=scenario_id,
        commit_sha=flow_commit,
        source="wire_flow",
        transport_protocol=TransportProtocol.QUIC,
        application_protocol=ApplicationProtocol.DOH,
        anomaly_score=float(row["flow_score"]),
        model_version="m6-synthetic-fixture",
        flow_feature_ref=f"fixture://{scenario_id}/flow",
        evidence_refs=[f"fixture://{scenario_id}/flow"],
    )
    records = [code, flow]
    verdict_name = row.get("verifier")
    if verdict_name:
        linked = row.get("verifier_link", "none") == "cross_layer"
        records.append(SandboxVerdict(
            verdict_id=f"sandbox-verdict-{scenario_id}-1",
            event_id=code.event_id if linked else f"orphan-event-{scenario_id}",
            alert_id=flow.alert_id if linked else f"orphan-alert-{scenario_id}",
            scenario_id=scenario_id,
            sandbox_type="synthetic-ablation-fixture",
            verdict=VerificationVerdict(verdict_name),
            harness_version=RUNNER_VERSION,
            execution_ms=1,
            transferred_bytes=64 if verdict_name == "PASS_EXPLOIT" else 0,
            evidence_refs=[f"fixture://{scenario_id}/sandbox/1"],
        ))
        if row.get("contradictory_verifier"):
            records.append(SandboxVerdict(
                verdict_id=f"sandbox-verdict-{scenario_id}-2",
                event_id=code.event_id,
                alert_id=flow.alert_id,
                scenario_id=scenario_id,
                sandbox_type="synthetic-ablation-fixture",
                verdict=VerificationVerdict.NO_EXPLOIT,
                harness_version=RUNNER_VERSION,
                execution_ms=1,
                transferred_bytes=0,
                evidence_refs=[f"fixture://{scenario_id}/sandbox/2"],
            ))
    return code, flow, records


def _binary_metrics(labels: list[bool], predictions: list[bool]) -> dict[str, Any]:
    tp = sum(1 for y, p in zip(labels, predictions) if y and p)
    fp = sum(1 for y, p in zip(labels, predictions) if not y and p)
    fn = sum(1 for y, p in zip(labels, predictions) if y and not p)
    tn = sum(1 for y, p in zip(labels, predictions) if not y and not p)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "samples": len(labels), "true_positive": tp, "false_positive": fp,
        "false_negative": fn, "true_negative": tn, "precision": precision,
        "recall": recall, "f1": f1,
    }


def _disposition_metrics(rows: list[dict[str, Any]], predictions: list[str]) -> dict[str, Any]:
    truths = [row["ground_truth_disposition"] for row in rows]
    matrix = {truth: {pred: 0 for pred in DISPOSITIONS} for truth in DISPOSITIONS}
    for truth, prediction in zip(truths, predictions):
        matrix[truth][prediction] += 1
    n = len(rows)
    return {
        "samples": n,
        "accuracy": sum(a == b for a, b in zip(truths, predictions)) / n if n else 0.0,
        "false_escalations": sum(p == "ESCALATE_BLOCK" and y != "ESCALATE_BLOCK" for y, p in zip(truths, predictions)),
        "false_dismissals": sum(p == "DISMISS_FP" and y != "DISMISS_FP" for y, p in zip(truths, predictions)),
        "human_review_rate": sum(p == "NEEDS_HUMAN" for p in predictions) / n if n else 0.0,
        "confusion_matrix": matrix,
    }


def _run_tta_ablation(seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    benign = [
        [2.2 + rng.uniform(-0.06, 0.06), 2.0 + rng.uniform(-0.06, 0.06)]
        for _ in range(40)
    ]
    attacks = [
        [8.0 + rng.uniform(-0.15, 0.15), 7.5 + rng.uniform(-0.15, 0.15)]
        for _ in range(10)
    ]
    threshold = 2.0
    frozen_fp = sum(max(abs(x), abs(y)) >= threshold for x, y in benign)
    frozen_tp = sum(max(abs(x), abs(y)) >= threshold for x, y in attacks)

    adapter = GatedFeatureAdapter(
        feature_count=2, anomaly_score_threshold=0.10,
        learning_rate=0.08, max_updates=100, max_mean_step=0.10,
    )
    adapter.initialize([0.0, 0.0])
    accepted = 0
    for sample in benign:
        decision = adapter.observe(
            sample, drift_detected=True, anomaly_score=0.05,
            analyst_confirmed_benign=True,
        )
        accepted += int(decision.accepted)
    adapted_fp = sum(
        max(abs(value) for value in adapter.transform(sample)) >= threshold
        for sample in benign
    )
    rejected_attacks = 0
    for sample in attacks:
        decision = adapter.observe(
            sample, drift_detected=True, anomaly_score=0.99,
            analyst_confirmed_benign=False,
        )
        rejected_attacks += int(not decision.accepted)
    adapted_tp = sum(
        max(abs(value) for value in adapter.transform(sample)) >= threshold
        for sample in attacks
    )
    return {
        "protocol": "controlled synthetic drift; drift signal injected, not learned by KSWIN",
        "seed": seed,
        "threshold": threshold,
        "benign_drift_samples": len(benign),
        "attack_burst_samples": len(attacks),
        "frozen_model": {
            "benign_false_positive_rate": frozen_fp / len(benign),
            "attack_recall": frozen_tp / len(attacks),
        },
        "gated_feature_tta": {
            "benign_false_positive_rate": adapted_fp / len(benign),
            "attack_recall": adapted_tp / len(attacks),
            "accepted_trusted_benign_updates": accepted,
            "rejected_untrusted_attack_updates": rejected_attacks,
            "adaptation_count": adapter.adaptation_count,
            "final_mean": adapter.state["mean"],
            "final_variance": adapter.state["variance"],
        },
        "interpretation_limit": (
            "Synthetic mechanism test only; it does not measure KSWIN detection delay, "
            "real encrypted-traffic performance, or production attack recall."
        ),
    }


def run_all(fixture_path: str | Path = DEFAULT_FIXTURE, *, seed: int = 42) -> dict[str, Any]:
    path = Path(fixture_path)
    raw = path.read_bytes()
    fixture = json.loads(raw)
    rows = fixture["scenarios"]
    if not rows:
        raise ValueError("M6 ablation fixture must contain scenarios")

    explicit_predictions: list[bool] = []
    scenario_only_predictions: list[bool] = []
    link_truth: list[bool] = []
    labeled_rows: list[dict[str, bool]] = []
    full_predictions: list[str] = []
    score_predictions: list[str] = []
    correlation_predictions: list[str] = []
    per_scenario = []

    for row in rows:
        code, flow, records = _build_records(row)
        incident = ProvenanceCorrelator().correlate(records, row["scenario_id"])
        has_edge = any(
            {edge.source_record_type, edge.target_record_type} == {"code_alert", "flow_alert"}
            for edge in incident.edges
        )
        decision = run_dialectical_triage(incident, records, use_langgraph=False)
        explicit_predictions.append(has_edge)
        scenario_only_predictions.append(True)
        link_truth.append(bool(row["ground_truth_cross_layer_link"]))
        high = max(float(row["code_score"]), float(row["flow_score"])) >= 0.5
        score_predictions.append("ESCALATE_BLOCK" if high else "DISMISS_FP")
        if has_edge and float(row["code_score"]) >= 0.5 and float(row["flow_score"]) >= 0.5:
            correlation_predictions.append("ESCALATE_BLOCK")
        elif has_edge and float(row["code_score"]) < 0.5 and float(row["flow_score"]) < 0.5:
            correlation_predictions.append("DISMISS_FP")
        else:
            correlation_predictions.append("NEEDS_HUMAN")
        full_predictions.append(decision.final_verdict)
        per_scenario.append({
            "scenario_id": row["scenario_id"],
            "ground_truth_disposition": row["ground_truth_disposition"],
            "m5_disposition": decision.final_verdict,
            "explicit_code_flow_edge": has_edge,
            "ground_truth_cross_layer_link": bool(row["ground_truth_cross_layer_link"]),
            "linked_alert_ids": decision.linked_alert_ids,
            "verifier_count": len(decision.sandbox_verdicts),
        })
        if row.get("is_attack") is not None:
            labeled_rows.append({
                "label": bool(row["is_attack"]),
                "prediction": high,
            })

    return {
        "runner_version": RUNNER_VERSION,
        "seed": seed,
        "fixture_version": fixture["fixture_version"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "python_version": platform.python_version(),
        "scenario_count": len(rows),
        "experiments": {
            "M6-E1-provenance": {
                "ground_truth_positive_links": sum(link_truth),
                "explicit_identifier_matching": _binary_metrics(link_truth, explicit_predictions),
                "scenario_only_grouping_baseline": _binary_metrics(link_truth, scenario_only_predictions),
                "isolated_detector_score_or_baseline_on_labeled_rows": _binary_metrics(
                    [r["label"] for r in labeled_rows],
                    [r["prediction"] for r in labeled_rows],
                ),
                "interpretation_limit": (
                    "Fixture-level provenance comparator only. Scenario-only grouping is a "
                    "deliberately permissive baseline, not an approved production rule."
                ),
            },
            "M6-E2-dialectical-triage": {
                "score_threshold_baseline": _disposition_metrics(rows, score_predictions),
                "cross_layer_without_verification_baseline": _disposition_metrics(rows, correlation_predictions),
                "full_investigator_challenger_judge": _disposition_metrics(rows, full_predictions),
                "per_scenario": per_scenario,
                "interpretation_limit": (
                    "Synthetic oracle cases exercise policy branches; this is not a human analyst study, "
                    "operational false-positive rate, or real-world triage benchmark."
                ),
            },
            "M6-E3-gated-tta": _run_tta_ablation(seed),
        },
    }


def _summary_markdown(result: dict[str, Any]) -> str:
    e1 = result["experiments"]["M6-E1-provenance"]
    e2 = result["experiments"]["M6-E2-dialectical-triage"]
    e3 = result["experiments"]["M6-E3-gated-tta"]
    lines = [
        "# M6 Synthetic Ablation Results",
        "",
        f"- Fixture: {result['fixture_version']} ({result['scenario_count']} scenarios)",
        f"- Fixture SHA-256: {result['fixture_sha256']}",
        f"- Runner: {result['runner_version']}",
        f"- Seed: {result['seed']}",
        "",
        "## E1 — Provenance matching",
        f"- Explicit identifier precision / recall / F1: {e1['explicit_identifier_matching']['precision']:.3f} / {e1['explicit_identifier_matching']['recall']:.3f} / {e1['explicit_identifier_matching']['f1']:.3f}",
        f"- Scenario-only precision / recall / F1: {e1['scenario_only_grouping_baseline']['precision']:.3f} / {e1['scenario_only_grouping_baseline']['recall']:.3f} / {e1['scenario_only_grouping_baseline']['f1']:.3f}",
        "",
        "## E2 — Dialectical triage",
        f"- Score-only accuracy: {e2['score_threshold_baseline']['accuracy']:.3f}",
        f"- Cross-layer / no-verifier accuracy: {e2['cross_layer_without_verification_baseline']['accuracy']:.3f}",
        f"- Full triad accuracy: {e2['full_investigator_challenger_judge']['accuracy']:.3f}",
        f"- Full triad human-review rate: {e2['full_investigator_challenger_judge']['human_review_rate']:.3f}",
        "",
        "## E3 — Gated feature TTA",
        f"- Frozen benign FPR: {e3['frozen_model']['benign_false_positive_rate']:.3f}",
        f"- Adapted benign FPR: {e3['gated_feature_tta']['benign_false_positive_rate']:.3f}",
        f"- Frozen attack recall: {e3['frozen_model']['attack_recall']:.3f}",
        f"- Adapted attack recall: {e3['gated_feature_tta']['attack_recall']:.3f}",
        f"- Trusted benign updates: {e3['gated_feature_tta']['accepted_trusted_benign_updates']}",
        "",
        "## Limitations",
        "These are measured outputs from deterministic synthetic fixtures. They validate implementation branches and reproducibility only. They are not public-dataset results, production SOC performance, KSWIN detection-delay results, or research proof of false-positive reduction.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CPU-only deterministic M6 synthetic ablations.")
    parser.add_argument("--fixture", default=str(DEFAULT_FIXTURE))
    parser.add_argument("--output-dir", default="artifacts/ablations/m6")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = run_all(args.fixture, seed=args.seed)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    (output / "summary.md").write_text(_summary_markdown(result), encoding="utf-8")
    print(_summary_markdown(result))


if __name__ == "__main__":
    main()
