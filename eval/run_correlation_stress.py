"""Deterministic synthetic stress test for cross-source provenance correlation."""
from __future__ import annotations
import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

RUNNER_VERSION = "correlation-stress-0.3.0"
IDENTITY_FIELDS = ("pr_id", "commit_sha", "build_id", "container_id")
STRONG_IDENTITY_FIELDS = ("build_id", "container_id")
BASELINES = ("explicit_identifier", "build_container_conflict_aware",
             "build_container_or_weak_fallback", "tuple_only", "tuple_time_window",
             "scenario_only_negative_control", "timestamp_only_negative_control")


def _identity_values(tag: str) -> dict[str, str]:
    return {"pr_id": f"pr-{tag}", "commit_sha": f"commit-{tag}",
            "build_id": f"build-{tag}", "container_id": f"container-{tag}"}


def _same_tuple(left: dict[str, Any], right: dict[str, Any]) -> bool:
    a, b = left.get("network_5tuple"), right.get("network_5tuple")
    return a is not None and b is not None and tuple(a) == tuple(b)


def explicit_identifier_match(left: dict[str, Any], right: dict[str, Any]) -> bool:
    """Mirror current host/network correlator: any one equal non-empty identity or shared evidence ref."""
    for field in IDENTITY_FIELDS:
        a, b = left.get(field), right.get(field)
        if a and b and a == b:
            return True
    return bool(set(left.get("evidence_refs", [])) & set(right.get("evidence_refs", [])))


def build_container_conflict_aware_match(
    left: dict[str, Any], right: dict[str, Any]
) -> bool:
    """Require exact build/container lineage or a non-conflicting exact evidence ref.

    A strong ID present on both sides but carrying different values is a hard
    conflict, even when another strong field or weak PR/commit identifier agrees.
    Missing values are not treated as mismatches. Scenario IDs and timestamps
    never create an edge.
    """
    conflicts = any(
        left.get(field) and right.get(field) and left[field] != right[field]
        for field in STRONG_IDENTITY_FIELDS
    )
    if conflicts:
        return False
    shared_strong_id = any(
        left.get(field) and left.get(field) == right.get(field)
        for field in STRONG_IDENTITY_FIELDS
    )
    shared_evidence_ref = bool(
        set(left.get("evidence_refs", [])) & set(right.get("evidence_refs", []))
    )
    return shared_strong_id or shared_evidence_ref


def build_container_or_weak_fallback_match(
    left: dict[str, Any], right: dict[str, Any]
) -> bool:
    """Allow PR/commit-only matching only when neither side has strong lineage.

    Strong-ID conflicts always reject. This comparator measures the recall/false-link
    tradeoff if a weak source-lineage fallback is accepted without execution identity.
    """
    conflicts = any(
        left.get(field) and right.get(field) and left[field] != right[field]
        for field in STRONG_IDENTITY_FIELDS
    )
    if conflicts:
        return False
    if build_container_conflict_aware_match(left, right):
        return True
    any_strong_id = any(
        left.get(field) or right.get(field) for field in STRONG_IDENTITY_FIELDS
    )
    shared_weak_id = any(
        left.get(field) and left.get(field) == right.get(field)
        for field in ("pr_id", "commit_sha")
    )
    return shared_weak_id and not any_strong_id


def provenance_triage_disposition(
    left: dict[str, Any], right: dict[str, Any], tuple_window_seconds: int
) -> str:
    """Separate verified links from weak/conflicting candidates for human review."""
    strong_conflicts = [
        field for field in STRONG_IDENTITY_FIELDS
        if left.get(field) and right.get(field) and left[field] != right[field]
    ]
    shared_strong = any(
        left.get(field) and left.get(field) == right.get(field)
        for field in STRONG_IDENTITY_FIELDS
    )
    weak_match = any(
        left.get(field) and left.get(field) == right.get(field)
        for field in ("pr_id", "commit_sha")
    )
    shared_evidence = bool(
        set(left.get("evidence_refs", [])) & set(right.get("evidence_refs", []))
    )
    has_association_clue = shared_strong or weak_match or shared_evidence
    if strong_conflicts and has_association_clue:
        return "NEEDS_HUMAN"
    if build_container_conflict_aware_match(left, right):
        return "VERIFIED_LINK"
    if weak_match or shared_evidence:
        return "NEEDS_HUMAN"
    delta = abs(int(left["timestamp_epoch_s"]) - int(right["timestamp_epoch_s"]))
    if _same_tuple(left, right) and delta <= tuple_window_seconds:
        return "NEEDS_HUMAN"
    return "NO_LINK"


def predict_pair(pair: dict[str, Any], tuple_window_seconds: int) -> dict[str, Any]:
    left, right = pair["left"], pair["right"]
    tuple_match = _same_tuple(left, right)
    delta = abs(int(left["timestamp_epoch_s"]) - int(right["timestamp_epoch_s"]))
    time_match = delta <= tuple_window_seconds
    return {
        "explicit_identifier": explicit_identifier_match(left, right),
        "build_container_conflict_aware": build_container_conflict_aware_match(left, right),
        "build_container_or_weak_fallback": build_container_or_weak_fallback_match(left, right),
        "tuple_only": tuple_match,
        "tuple_time_window": tuple_match and time_match,
        "scenario_only_negative_control": left["scenario_id"] == right["scenario_id"],
        "timestamp_only_negative_control": time_match,
        "triage_disposition": provenance_triage_disposition(left, right, tuple_window_seconds),
    }


def _make_tuple(rng: random.Random, nat_translated: bool = False) -> list[Any]:
    if nat_translated:
        source_ip, source_port = f"198.51.100.{rng.randint(1, 254)}", rng.randint(20000, 59999)
    else:
        source_ip, source_port = f"192.0.2.{rng.randint(1, 254)}", rng.randint(40000, 59999)
    return [source_ip, source_port, "203.0.113.80", 443, "tcp"]


def generate_pairs(seed: int = 42, replicates: int = 100) -> list[dict[str, Any]]:
    if replicates < 1:
        raise ValueError("replicates must be at least 1")
    rng = random.Random(seed)
    pairs: list[dict[str, Any]] = []
    for group_index in range(replicates):
        group_id = f"group-{group_index:04d}"
        base_time = 1_800_000_000 + group_index * 10_000 + rng.randint(0, 500)
        base_tuple, nat_tuple = _make_tuple(rng), _make_tuple(rng, nat_translated=True)

        def add(condition: str, linked: bool, shared_fields: tuple[str, ...] = (),
                shared_ref: bool = False, left_tuple: list[Any] | None = None,
                right_tuple: list[Any] | None = None, time_delta: int = 2,
                omit_fields: tuple[str, ...] = ()) -> None:
            pair_id = f"{group_id}-{condition}"
            left_ids = _identity_values(f"{pair_id}-host")
            right_ids = _identity_values(f"{pair_id}-network")
            for field in shared_fields:
                right_ids[field] = left_ids[field]
            for field in omit_fields:
                left_ids.pop(field, None)
                right_ids.pop(field, None)
            left_refs, right_refs = [f"artifact://{pair_id}/host"], [f"artifact://{pair_id}/network"]
            if shared_ref:
                ref = f"artifact://{pair_id}/shared-evidence"
                left_refs.append(ref)
                right_refs.append(ref)
            left = {
                "event_id": f"host-event-{pair_id}", "scenario_id": pair_id,
                "timestamp_epoch_s": base_time, "network_5tuple": left_tuple,
                "evidence_refs": left_refs, **left_ids,
            }
            right = {
                "event_id": f"network-event-{pair_id}", "scenario_id": pair_id,
                "timestamp_epoch_s": base_time + time_delta, "network_5tuple": right_tuple,
                "evidence_refs": right_refs, **right_ids,
            }
            pairs.append({"pair_id": pair_id, "group_id": group_id, "condition": condition,
                          "ground_truth_link": linked, "left": left, "right": right})

        add("clean_linked", True, IDENTITY_FIELDS, left_tuple=base_tuple, right_tuple=base_tuple)
        add("nat_rewritten_linked", True, IDENTITY_FIELDS, left_tuple=base_tuple, right_tuple=nat_tuple)
        add("clock_skew_linked", True, IDENTITY_FIELDS, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=300)
        add("delayed_telemetry_linked", True, IDENTITY_FIELDS, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=1800)
        add("partial_ids_linked", True, ("build_id", "container_id"), left_tuple=base_tuple,
            right_tuple=base_tuple, omit_fields=("pr_id", "commit_sha"))
        add("evidence_reference_linked", True, shared_ref=True, left_tuple=base_tuple,
            right_tuple=base_tuple, time_delta=10, omit_fields=("build_id", "container_id"))
        add("missing_lineage_linked", True, left_tuple=base_tuple, right_tuple=base_tuple)
        add("tuple_unavailable_linked", True, IDENTITY_FIELDS, left_tuple=None, right_tuple=base_tuple)
        add("build_only_linked", True, ("build_id",), left_tuple=base_tuple,
            right_tuple=base_tuple, omit_fields=("container_id",))
        add("container_only_linked", True, ("container_id",), left_tuple=base_tuple,
            right_tuple=base_tuple, omit_fields=("build_id",))
        add("commit_only_linked", True, ("commit_sha",), left_tuple=base_tuple,
            right_tuple=base_tuple, omit_fields=("pr_id", "build_id", "container_id"))
        add("pr_only_linked", True, ("pr_id",), left_tuple=base_tuple,
            right_tuple=base_tuple, omit_fields=("commit_sha", "build_id", "container_id"))
        add("unrelated_same_tuple_close", False, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=2)
        add("unrelated_same_tuple_far", False, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=1800)
        add("endpoint_reuse_close", False, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=15)
        add("endpoint_reuse_far", False, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=3600)
        add("reused_container_id_unrelated", False, ("container_id",), left_tuple=base_tuple, right_tuple=nat_tuple)
        add("shared_commit_distinct_build_unrelated", False, ("commit_sha",), left_tuple=base_tuple, right_tuple=nat_tuple)
        add("shared_build_distinct_container_unrelated", False, ("build_id",),
            left_tuple=base_tuple, right_tuple=nat_tuple)
        add("shared_evidence_conflicting_strong_ids_unrelated", False, shared_ref=True,
            left_tuple=base_tuple, right_tuple=nat_tuple)
        add("commit_only_unrelated", False, ("commit_sha",), left_tuple=base_tuple,
            right_tuple=nat_tuple, omit_fields=("pr_id", "build_id", "container_id"))
        add("pr_only_unrelated", False, ("pr_id",), left_tuple=base_tuple,
            right_tuple=nat_tuple, omit_fields=("commit_sha", "build_id", "container_id"))
        add("unrelated_near_different_tuple", False, left_tuple=base_tuple, right_tuple=nat_tuple)
        add("unrelated_same_tuple_clock_skew", False, left_tuple=base_tuple, right_tuple=base_tuple, time_delta=300)
    return pairs


def _metrics(labels: list[bool], predictions: list[bool]) -> dict[str, Any]:
    tp = sum(y and p for y, p in zip(labels, predictions))
    fp = sum((not y) and p for y, p in zip(labels, predictions))
    fn = sum(y and (not p) for y, p in zip(labels, predictions))
    tn = sum((not y) and (not p) for y, p in zip(labels, predictions))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total = len(labels)
    return {"pairs": total, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": precision, "recall": recall, "specificity": specificity,
            "f1": f1, "accuracy": (tp + tn) / total if total else 0.0,
            "false_link_rate": fp / (fp + tn) if fp + tn else 0.0,
            "missed_link_rate": fn / (fn + tp) if fn + tp else 0.0}


def evaluate(pairs: list[dict[str, Any]], tuple_window_seconds: int = 30) -> dict[str, Any]:
    if tuple_window_seconds < 0:
        raise ValueError("tuple_window_seconds cannot be negative")
    if not pairs:
        raise ValueError("at least one candidate pair is required")
    labels = [bool(p["ground_truth_link"]) for p in pairs]
    pair_predictions = [predict_pair(p, tuple_window_seconds) for p in pairs]
    predictions = {name: [item[name] for item in pair_predictions] for name in BASELINES}
    aggregate = {name: _metrics(labels, predictions[name]) for name in BASELINES}
    dispositions = [item["triage_disposition"] for item in pair_predictions]
    disposition_summary = {
        status: {
            "pairs": sum(value == status for value in dispositions),
            "linked_pairs": sum(value == status and labels[i]
                                for i, value in enumerate(dispositions)),
            "unrelated_pairs": sum(value == status and not labels[i]
                                   for i, value in enumerate(dispositions)),
        }
        for status in ("VERIFIED_LINK", "NEEDS_HUMAN", "NO_LINK")
    }
    by_condition: dict[str, Any] = {}
    for condition in sorted({p["condition"] for p in pairs}):
        indices = [i for i, p in enumerate(pairs) if p["condition"] == condition]
        by_condition[condition] = {
            name: _metrics([labels[i] for i in indices], [predictions[name][i] for i in indices])
            for name in BASELINES
        }
    pair_results = []
    for i, pair in enumerate(pairs):
        left, right = pair["left"], pair["right"]
        pair_results.append({
            "pair_id": pair["pair_id"], "group_id": pair["group_id"],
            "condition": pair["condition"], "ground_truth_link": labels[i],
            "predictions": {name: predictions[name][i] for name in BASELINES},
            "triage_disposition": dispositions[i],
            "timestamp_delta_seconds": abs(left["timestamp_epoch_s"] - right["timestamp_epoch_s"]),
            "tuple_equal": _same_tuple(left, right),
            "shared_identity_fields": [field for field in IDENTITY_FIELDS
                                       if left.get(field) and left.get(field) == right.get(field)],
            "shared_strong_identity_fields": [field for field in STRONG_IDENTITY_FIELDS
                                              if left.get(field) and left.get(field) == right.get(field)],
            "strong_identity_conflicts": [field for field in STRONG_IDENTITY_FIELDS
                                          if left.get(field) and right.get(field)
                                          and left[field] != right[field]],
            "shared_evidence_refs": sorted(set(left["evidence_refs"]) & set(right["evidence_refs"])),
        })
    return {
        "runner_version": RUNNER_VERSION, "tuple_window_seconds": tuple_window_seconds,
        "pair_count": len(pairs), "group_count": len({p["group_id"] for p in pairs}),
        "positive_pairs": sum(labels), "negative_pairs": len(labels) - sum(labels),
        "baseline_metrics": aggregate, "condition_metrics": by_condition,
        "triage_disposition_summary": disposition_summary,
        "pair_results": pair_results,
        "interpretation_limits": [
            "All events, labels, identifiers, tuples and timestamps are generated synthetic fixtures.",
            "Explicit matching mirrors the current host/network rule: any one equal non-empty PR, commit, build or container ID, or exact shared evidence reference.",
            "The build/container comparator is a research-only conservative variant: it rejects conflicting strong IDs and otherwise requires a shared build/container ID or exact shared evidence reference.",
            "The weak-fallback comparator permits a shared PR/commit only when neither side exposes build/container identity; it is intentionally measured for false-link risk.",
            "Triage dispositions separate VERIFIED_LINK from NEEDS_HUMAN candidates and NO_LINK; weak IDs, strong-ID conflicts, and close tuple/time hints never create verified edges.",
            "An exact evidence reference is treated as strong only when no build/container contradiction is present; producer authenticity and reference lifecycle remain unverified.",
            "Reused or overly broad identifiers are deliberate negative challenges, not evidence that production identity producers are compromised.",
            "The tuple-time threshold is a configurable synthetic window, not a reproduction of CrossHound's dataset-specific thresholds.",
            "No detector, model, malware sample, packet payload or external dataset is used.",
            "Results measure comparator behavior on a designed scenario matrix, not real-world detection or SOC performance.",
        ],
    }


def write_report(result: dict[str, Any], pairs: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    pair_lines = [json.dumps(p, sort_keys=True, separators=(",", ":"), allow_nan=False) for p in pairs]
    pair_bytes = ("\n".join(pair_lines) + "\n").encode("utf-8")
    (output_dir / "pairs.jsonl").write_bytes(pair_bytes)
    result["pair_dataset_sha256"] = hashlib.sha256(pair_bytes).hexdigest()
    result["pair_dataset_file"] = "pairs.jsonl"
    (output_dir / "results.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")

    labels = {
        "explicit_identifier": "Current OR: any explicit ID / exact evidence ref",
        "build_container_conflict_aware": "Build/container conflict-aware (strict)",
        "build_container_or_weak_fallback": "Conflict-aware + weak PR/commit fallback",
        "tuple_only": "Exact network 5-tuple only",
        "tuple_time_window": "Exact 5-tuple + configured time window",
        "scenario_only_negative_control": "Scenario-only (negative control)",
        "timestamp_only_negative_control": "Timestamp-only (negative control)",
    }
    lines = [
        "# Synthetic Correlation Stress Results", "",
        f"Runner: {result['runner_version']}",
        f"Pairs: {result['pair_count']} across {result['group_count']} synthetic groups",
        f"Positive / negative pairs: {result['positive_pairs']} / {result['negative_pairs']}",
        f"Tuple-time window: {result['tuple_window_seconds']} seconds",
        f"Pair dataset SHA-256: {result['pair_dataset_sha256']}", "",
        "| Comparator | Precision | Recall | F1 | False-link rate | Missed-link rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in BASELINES:
        row = result["baseline_metrics"][name]
        lines.append(f"| {labels[name]} | {row['precision']:.3f} | {row['recall']:.3f} | "
                     f"{row['f1']:.3f} | {row['false_link_rate']:.3f} | {row['missed_link_rate']:.3f} |")
    lines.extend([
        "", "## Interpretation", "",
        "The matrix covers NAT rewriting, clock skew, delayed telemetry, partial/missing lineage, unavailable tuple metadata, endpoint reuse, repeated tuples, reused identifiers, strong-ID conflicts, and evidence-reference conflicts.",
        "The build/container comparator is deliberately conservative: a shared weak PR/commit ID cannot override a conflicting build/container ID; missing strong-ID fields alone are not treated as conflicts.",
        "Inspect results.json for condition-level metrics, strong-ID conflicts, pair predictions and triage dispositions.",
        "",
        "| Triage disposition | Candidate pairs | Linked oracle pairs | Unrelated oracle pairs |",
        "|---|---:|---:|---:|",
        *[f"| {status} | {metrics['pairs']} | {metrics['linked_pairs']} | {metrics['unrelated_pairs']} |"
          for status, metrics in result["triage_disposition_summary"].items()],
        "", "Triage candidates are not graph edges. Weak IDs, conflicts and tuple/time proximity are review context only.",
        "", "All results are synthetic mechanism evidence. The configured time window is not a reproduced CrossHound threshold. No production performance claim follows.", "",
    ])
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--replicates", type=int, default=100)
    parser.add_argument("--tuple-window-seconds", type=int, default=30)
    parser.add_argument("--output-dir", default="artifacts/research/correlation")
    args = parser.parse_args()
    pairs = generate_pairs(seed=args.seed, replicates=args.replicates)
    result = evaluate(pairs, tuple_window_seconds=args.tuple_window_seconds)
    write_report(result, pairs, Path(args.output_dir))
    print((Path(args.output_dir) / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
