"""Leakage-aware binary benchmark evaluator for held-out SOC datasets.

Input is JSONL predictions with sample_id, group_id, split, label, and score.
The threshold is selected on validation only; the test split is evaluated once.
No third-party metric package is required.
"""
from __future__ import annotations
import argparse, hashlib, json, math, platform, random, re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
SPLITS = ("train", "validation", "test")
METRIC_NAMES = ("precision", "recall", "f1", "false_positive_rate", "balanced_accuracy", "average_precision", "roc_auc", "brier_score", "expected_calibration_error")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _require_review_timestamp(value: Any, field: str) -> str:
    text = _require_text(value, field)
    try:
        parsed = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return text


def _require_review_evidence(record: dict[str, Any], prefix: str) -> None:
    evidence_url = _require_text(record.get("evidence_url"), f"{prefix}.evidence_url")
    parsed = urlsplit(evidence_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"{prefix}.evidence_url must be an HTTPS reference without embedded credentials")
    evidence_sha256 = record.get("evidence_sha256")
    if not isinstance(evidence_sha256, str) or not SHA256_RE.fullmatch(evidence_sha256):
        raise ValueError(f"{prefix}.evidence_sha256 must be a 64-character SHA-256")


def _validate_license_review(manifest: dict[str, Any]) -> dict[str, Any]:
    review = manifest.get("license_review")
    if not isinstance(review, dict):
        raise ValueError("dataset manifest requires a license_review object")
    if review.get("approved") is not True:
        raise ValueError("license_review must explicitly set approved=true")
    license_expression = _require_text(
        review.get("license_expression"), "license_review.license_expression"
    )
    if license_expression != manifest["license"]:
        raise ValueError("license_review.license_expression must match the manifest license")
    for field in ("basis", "approval_reference", "reviewed_by"):
        _require_text(review.get(field), f"license_review.{field}")
    _require_review_timestamp(review.get("reviewed_at"), "license_review.reviewed_at")
    approved_uses = review.get("approved_uses")
    allowed_uses = {"training", "evaluation", "redistribution"}
    if (
        not isinstance(approved_uses, list)
        or not approved_uses
        or any(not isinstance(item, str) or item not in allowed_uses for item in approved_uses)
        or len(set(approved_uses)) != len(approved_uses)
    ):
        raise ValueError(
            "license_review.approved_uses must be a non-empty unique list of training, evaluation, or redistribution"
        )
    if "evaluation" not in approved_uses:
        raise ValueError("license_review must explicitly permit evaluation")
    _require_review_evidence(review, "license_review")
    return review


def _validate_label_provenance(manifest: dict[str, Any]) -> dict[str, Any]:
    provenance = manifest.get("label_provenance")
    if not isinstance(provenance, dict):
        raise ValueError("dataset manifest requires a label_provenance object")
    for field in (
        "label_source",
        "annotation_protocol",
        "adjudication_policy",
        "review_reference",
        "reviewed_by",
        "agreement_metric",
        "positive_label_definition",
        "negative_label_definition",
        "unknown_policy",
    ):
        _require_text(provenance.get(field), f"label_provenance.{field}")
    _require_review_timestamp(
        provenance.get("reviewed_at"), "label_provenance.reviewed_at"
    )
    reviewers = provenance.get("independent_reviewers")
    if (
        not isinstance(reviewers, list)
        or len(reviewers) < 2
        or any(not isinstance(item, str) or not item.strip() for item in reviewers)
        or len({item.strip() for item in reviewers}) < 2
    ):
        raise ValueError("label provenance must identify at least two independent reviewers")
    agreement_metric = provenance.get("agreement_metric")
    metric_ranges = {
        "cohens_kappa": (-1.0, 1.0),
        "fleiss_kappa": (-1.0, 1.0),
        "krippendorff_alpha": (-1.0, 1.0),
        "percentage_agreement": (0.0, 1.0),
    }
    if agreement_metric not in metric_ranges:
        raise ValueError("label_provenance.agreement_metric must name a supported categorical agreement metric")
    lower, upper = metric_ranges[agreement_metric]
    agreement = provenance.get("inter_rater_agreement")
    threshold = provenance.get("agreement_threshold")
    for field, value in (
        ("inter_rater_agreement", agreement),
        ("agreement_threshold", threshold),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"label_provenance.{field} must be numeric")
        if not math.isfinite(float(value)) or not lower <= float(value) <= upper:
            raise ValueError(
                f"label_provenance.{field} must be finite and between {lower:g} and {upper:g} for {agreement_metric}"
            )
    if float(agreement) < float(threshold):
        raise ValueError("label_provenance inter-rater agreement is below its declared threshold")
    _require_review_evidence(provenance, "label_provenance")
    return provenance


def load_dataset_manifest(path: str | Path) -> tuple[dict[str, Any], str]:
    raw = Path(path).read_bytes()
    try:
        manifest = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid dataset manifest JSON: {exc.msg}") from exc
    if not isinstance(manifest, dict):
        raise ValueError("dataset manifest must be a JSON object")
    if manifest.get("manifest_schema_version") != "2.0.0":
        raise ValueError("dataset manifest must declare manifest_schema_version='2.0.0'")
    for field in ("dataset_id", "release", "source_url", "license", "feature_version", "label_policy"):
        _require_text(manifest.get(field), field)
    if manifest.get("license_verified") is not True:
        raise ValueError("dataset manifest must explicitly set license_verified=true")
    if manifest.get("labels_verified") is not True:
        raise ValueError("dataset manifest must explicitly set labels_verified=true")
    dataset_hash = manifest.get("dataset_sha256")
    if not isinstance(dataset_hash, str) or not SHA256_RE.fullmatch(dataset_hash):
        raise ValueError("dataset_sha256 must be a verified 64-character SHA-256")
    _validate_license_review(manifest)
    _validate_label_provenance(manifest)
    return manifest, hashlib.sha256(raw).hexdigest()


def validate_training_dataset_manifest(
    manifest_path: str | Path,
    dataset_path: str | Path,
    dataset_id: str,
) -> tuple[dict[str, Any], str]:
    """Require a reviewed, training-authorised manifest bound to exact graph JSONL."""
    manifest, manifest_sha256 = load_dataset_manifest(manifest_path)
    if manifest["dataset_id"] != dataset_id:
        raise ValueError("training dataset_id does not match the reviewed manifest")
    if "training" not in manifest["license_review"]["approved_uses"]:
        raise ValueError("license_review does not permit training use")
    actual_dataset_sha256 = sha256_file(dataset_path)
    if manifest["dataset_sha256"] != actual_dataset_sha256:
        raise ValueError("training dataset SHA-256 does not match the reviewed manifest")
    return manifest, manifest_sha256
def load_predictions(path: str | Path, dataset_id: str, dataset_sha256: str) -> list[dict[str, Any]]:
    rows, seen = [], set()
    group_splits = defaultdict(set)
    split_counts = {name: 0 for name in SPLITS}
    split_labels = {name: set() for name in SPLITS}
    split_group_labels = {
        name: {label: set() for label in (0, 1)}
        for name in SPLITS
    }
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid predictions JSONL line {line_number}: {exc.msg}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"predictions line {line_number} must be an object")
            sample_id = _require_text(row.get("sample_id"), "sample_id")
            group_id = _require_text(row.get("group_id"), "group_id")
            row_dataset = _require_text(row.get("dataset_id"), "dataset_id")
            row_dataset_sha = _require_text(row.get("dataset_sha256"), "dataset_sha256")
            split = _require_text(row.get("split"), "split")
            if row_dataset != dataset_id:
                raise ValueError(f"predictions line {line_number}: dataset_id does not match manifest")
            if row_dataset_sha != dataset_sha256:
                raise ValueError(f"predictions line {line_number}: dataset_sha256 does not match manifest")
            if split not in SPLITS:
                raise ValueError(f"predictions line {line_number}: invalid split {split!r}")
            if sample_id in seen:
                raise ValueError(f"duplicate sample_id: {sample_id}")
            seen.add(sample_id)
            label = row.get("label")
            if type(label) is not int or label not in (0, 1):
                raise ValueError(f"predictions line {line_number}: label must be integer 0 or 1")
            row_source_commit = _require_text(
                row.get("source_commit"), "source_commit"
            )
            if not GIT_SHA_RE.fullmatch(row_source_commit):
                raise ValueError(
                    f"predictions line {line_number}: source_commit must be a 7-40 character Git SHA"
                )
            score = row.get("score")
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ValueError(f"predictions line {line_number}: score must be numeric")
            score = float(score)
            if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValueError(f"predictions line {line_number}: score must be finite in [0, 1]")
            latency = row.get("inference_latency_ms")
            if latency is not None:
                if isinstance(latency, bool) or not isinstance(latency, (int, float)):
                    raise ValueError(f"predictions line {line_number}: inference_latency_ms must be numeric")
                latency = float(latency)
                if not math.isfinite(latency) or latency < 0:
                    raise ValueError(f"predictions line {line_number}: inference_latency_ms must be finite and non-negative")
            model_id = _require_text(row.get("model_id", "unspecified"), "model_id")
            group_splits[group_id].add(split)
            split_counts[split] += 1
            split_labels[split].add(label)
            split_group_labels[split][label].add(group_id)
            rows.append({"sample_id": sample_id, "group_id": group_id, "dataset_id": row_dataset,
                         "split": split, "label": label, "score": score, "model_id": model_id,
                         "source_commit": row_source_commit.lower(),
                         "dataset_sha256": row_dataset_sha,
                         "family": row.get("family"), "timestamp": row.get("timestamp"),
                         "inference_latency_ms": latency})
    if not rows:
        raise ValueError("predictions file contains no rows")
    leaking = {group: sorted(splits) for group, splits in group_splits.items() if len(splits) > 1}
    if leaking:
        group, splits = next(iter(leaking.items()))
        raise ValueError(f"group leakage across splits: {group} appears in {splits}")
    for split in SPLITS:
        if split_counts[split] == 0:
            raise ValueError(f"predictions require a non-empty {split} split")
        if split_labels[split] != {0, 1}:
            raise ValueError(f"{split} split must contain both binary classes")
        unsupported = {
            label: len(group_ids)
            for label, group_ids in split_group_labels[split].items()
            if len(group_ids) < 2
        }
        if unsupported:
            raise ValueError(
                f"{split} split must represent each class in at least two independent groups; "
                f"group counts={unsupported}"
            )
    return rows


def _confusion(labels: list[int], scores: list[float], threshold: float) -> dict[str, int]:
    tp = fp = tn = fn = 0
    for label, score in zip(labels, scores):
        predicted = score >= threshold
        if label == 1 and predicted: tp += 1
        elif label == 0 and predicted: fp += 1
        elif label == 0: tn += 1
        else: fn += 1
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def _average_precision(labels: list[int], scores: list[float]) -> float:
    positives = sum(labels)
    if positives == 0: raise ValueError("average precision requires positive labels")
    ordered = sorted(zip(scores, labels), key=lambda item: item[0], reverse=True)
    true_positive, false_positive, previous_true_positive = 0, 0, 0
    total = 0.0
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][0] == ordered[index][0]:
            end += 1
        group_labels = [label for _, label in ordered[index:end]]
        true_positive += sum(group_labels)
        false_positive += len(group_labels) - sum(group_labels)
        gained = true_positive - previous_true_positive
        precision_at_threshold = true_positive / (true_positive + false_positive)
        total += (gained / positives) * precision_at_threshold
        previous_true_positive = true_positive
        index = end
    return total


def _roc_auc(labels: list[int], scores: list[float]) -> float:
    positives = sum(labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0: raise ValueError("ROC-AUC requires both binary classes")
    ordered = sorted(zip(scores, labels), key=lambda item: item[0])
    positive_rank_sum, index = 0.0, 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][0] == ordered[index][0]: end += 1
        average_rank = ((index + 1) + end) / 2.0
        positive_rank_sum += average_rank * sum(label for _, label in ordered[index:end])
        index = end
    return (positive_rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def compute_metrics(labels: list[int], scores: list[float], threshold: float) -> dict[str, Any]:
    if len(labels) != len(scores) or not labels: raise ValueError("labels and scores must be non-empty and equal length")
    if set(labels) != {0, 1}: raise ValueError("metrics require both binary classes")
    counts = _confusion(labels, scores, threshold)
    tp, fp, tn, fn = (counts[key] for key in ("tp", "fp", "tn", "fn"))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    brier_score = sum((score - label) ** 2 for label, score in zip(labels, scores)) / len(labels)
    calibration_bins = 10
    bins = [[] for _ in range(calibration_bins)]
    for label, score in zip(labels, scores):
        index = min(int(score * calibration_bins), calibration_bins - 1)
        bins[index].append((label, score))
    expected_calibration_error = sum(
        (len(bucket) / len(labels))
        * abs(
            sum(label for label, _ in bucket) / len(bucket)
            - sum(score for _, score in bucket) / len(bucket)
        )
        for bucket in bins if bucket
    )
    return {**counts, "samples": len(labels), "prevalence": sum(labels) / len(labels),
            "precision": precision, "recall": recall, "specificity": specificity,
            "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0, "f1": f1,
            "balanced_accuracy": (recall + specificity) / 2.0,
            "average_precision": _average_precision(labels, scores),
            "roc_auc": _roc_auc(labels, scores), "brier_score": brier_score,
            "expected_calibration_error": expected_calibration_error,
            "calibration_bins": calibration_bins, "threshold": threshold}


def summarize_family_slices(
    rows: list[dict[str, Any]],
    threshold: float,
    *,
    minimum_groups_per_class: int = 2,
) -> dict[str, Any]:
    """Report held-out per-family results without hiding under-supported slices."""
    if minimum_groups_per_class < 2:
        raise ValueError("minimum_groups_per_class must be at least 2")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        family = row.get("family")
        if family is None or not isinstance(family, str) or not family.strip():
            family = "unassigned"
        grouped[family].append(row)

    results: dict[str, Any] = {}
    for family in sorted(grouped):
        family_rows = grouped[family]
        label_groups = {
            label: {row["group_id"] for row in family_rows if row["label"] == label}
            for label in (0, 1)
        }
        support = {str(label): len(label_groups[label]) for label in (0, 1)}
        enough = all(
            len(label_groups[label]) >= minimum_groups_per_class
            for label in (0, 1)
        )
        entry: dict[str, Any] = {
            "samples": len(family_rows),
            "groups": len({row["group_id"] for row in family_rows}),
            "independent_groups_by_label": support,
            "minimum_groups_per_class": minimum_groups_per_class,
        }
        if enough:
            entry["status"] = "reported"
            entry["metrics"] = compute_metrics(
                [row["label"] for row in family_rows],
                [row["score"] for row in family_rows],
                threshold,
            )
        else:
            entry["status"] = "insufficient_independent_group_support"
            entry["metrics"] = None
        results[family] = entry
    return {
        "unit": "family value supplied by dataset label protocol",
        "threshold_source": "validation",
        "minimum_groups_per_class": minimum_groups_per_class,
        "slices": results,
        "warning": (
            "Family slices are descriptive and do not replace a separately held-out "
            "unseen-family test. Under-supported slices are shown without metrics."
        ),
    }


def summarize_latency(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarise explicitly measured per-sample inference latency."""
    measured = sorted(
        float(row["inference_latency_ms"])
        for row in rows
        if row.get("inference_latency_ms") is not None
    )
    total = len(rows)

    def percentile(probability: float) -> float | None:
        if not measured:
            return None
        rank = max(1, math.ceil(probability * len(measured)))
        return measured[rank - 1]

    return {
        "unit": "milliseconds",
        "samples": total,
        "measured_samples": len(measured),
        "coverage": len(measured) / total if total else 0.0,
        "mean_ms": sum(measured) / len(measured) if measured else None,
        "p50_ms": percentile(0.50),
        "p95_ms": percentile(0.95),
        "p99_ms": percentile(0.99),
        "max_ms": measured[-1] if measured else None,
    }


def select_threshold(labels: list[int], scores: list[float], target_recall: float) -> dict[str, float]:
    if not 0.0 < target_recall <= 1.0: raise ValueError("target_recall must be in (0, 1]")
    if len(labels) != len(scores) or set(labels) != {0, 1}:
        raise ValueError("validation threshold selection requires both classes")
    eligible = []
    for threshold in sorted({0.0, *scores}):
        metrics = compute_metrics(labels, scores, threshold)
        if metrics["recall"] >= target_recall:
            eligible.append((threshold, metrics["false_positive_rate"], metrics["recall"]))
    if not eligible: raise ValueError("no validation threshold met the target recall")
    threshold, validation_fpr, validation_recall = max(eligible, key=lambda item: item[0])
    return {"threshold": threshold, "target_recall": target_recall,
            "validation_recall": validation_recall, "validation_false_positive_rate": validation_fpr}


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered: raise ValueError("cannot calculate a quantile from no values")
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    if lower == upper: return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def group_bootstrap_intervals(rows: list[dict[str, Any]], threshold: float, *,
                              iterations: int = 1000, seed: int = 42) -> dict[str, Any]:
    if iterations < 1: raise ValueError("bootstrap iterations must be at least 1")
    grouped = defaultdict(list)
    for row in rows: grouped[row["group_id"]].append(row)
    group_ids = sorted(grouped)
    if len(group_ids) < 2: raise ValueError("group bootstrap requires at least two independent groups")
    rng = random.Random(seed)
    samples = {name: [] for name in METRIC_NAMES}
    valid, attempts = 0, 0
    max_attempts = max(iterations * 20, iterations + 100)
    while valid < iterations and attempts < max_attempts:
        attempts += 1
        selected = [rng.choice(group_ids) for _ in group_ids]
        replicate = [row for group_id in selected for row in grouped[group_id]]
        labels = [row["label"] for row in replicate]
        if set(labels) != {0, 1}: continue
        metrics = compute_metrics(labels, [row["score"] for row in replicate], threshold)
        for name in METRIC_NAMES: samples[name].append(float(metrics[name]))
        valid += 1
    intervals = {name: ({"lower_95": _quantile(values, 0.025), "upper_95": _quantile(values, 0.975)}
                        if values else None) for name, values in samples.items()}
    return {"unit": "group_id (sample/session/contract group)", "requested_iterations": iterations,
            "valid_iterations": valid, "attempts": attempts, "seed": seed,
            "confidence_level": 0.95, "intervals": intervals,
            "warning": None if valid == iterations else "Some bootstrap replicates lacked both classes and were omitted."}


def validate_chronological_splits(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Require strict train -> validation -> test chronology using source timestamps."""
    by_split = {name: [row for row in rows if row["split"] == name] for name in SPLITS}
    bounds: dict[str, dict[str, str]] = {}
    parsed_bounds = {}
    for split in SPLITS:
        timestamps = []
        for row in by_split[split]:
            raw = row.get("timestamp")
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError(
                    f"chronological evaluation requires timestamp on every {split} prediction"
                )
            try:
                value = datetime.fromisoformat(
                    raw[:-1] + "+00:00" if raw.endswith("Z") else raw
                )
            except ValueError as exc:
                raise ValueError(
                    f"chronological evaluation timestamp must be ISO-8601: {raw!r}"
                ) from exc
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("chronological evaluation timestamps must include a timezone")
            timestamps.append(value)
        if not timestamps:
            raise ValueError(f"chronological evaluation requires a non-empty {split} split")
        parsed_bounds[split] = (min(timestamps), max(timestamps))
        bounds[split] = {
            "start": min(timestamps).isoformat(),
            "end": max(timestamps).isoformat(),
        }

    if not (
        parsed_bounds["train"][1] < parsed_bounds["validation"][0]
        and parsed_bounds["validation"][1] < parsed_bounds["test"][0]
    ):
        raise ValueError(
            "chronological split leakage: require max(train) < min(validation) "
            "<= max(validation) < min(test)"
        )
    return {
        "chronological": True,
        "timestamp_field": "timestamp",
        "split_time_bounds": bounds,
        "strict_order": "max(train) < min(validation) and max(validation) < min(test)",
    }


def run_benchmark(predictions_path: str | Path, manifest_path: str | Path, *,
                  source_commit: str, target_recall: float = 0.90,
                  bootstrap_iterations: int = 1000, seed: int = 42) -> dict[str, Any]:
    if not GIT_SHA_RE.fullmatch(source_commit):
        raise ValueError("source_commit must be a 7-40 character hexadecimal Git SHA")
    manifest, manifest_hash = load_dataset_manifest(manifest_path)
    rows = load_predictions(
        predictions_path, manifest["dataset_id"], manifest["dataset_sha256"]
    )
    evaluation_protocol = manifest.get("evaluation_protocol", {})
    if not isinstance(evaluation_protocol, dict):
        raise ValueError("evaluation_protocol must be an object when present")
    temporal_audit = None
    if evaluation_protocol.get("temporal_order_required") is True:
        temporal_audit = validate_chronological_splits(rows)
    prediction_commits = {row["source_commit"] for row in rows}
    if prediction_commits != {source_commit.lower()}:
        raise ValueError(
            "prediction source_commit does not match the requested benchmark source_commit"
        )
    by_split = {name: [row for row in rows if row["split"] == name] for name in SPLITS}
    threshold = select_threshold([row["label"] for row in by_split["validation"]],
                                 [row["score"] for row in by_split["validation"]], target_recall)
    group_support = {
        split: {
            str(label): len({
                row["group_id"] for row in by_split[split]
                if row["label"] == label
            })
            for label in (0, 1)
        }
        for split in SPLITS
    }
    test_rows = by_split["test"]
    test_metrics = compute_metrics([row["label"] for row in test_rows],
                                   [row["score"] for row in test_rows], threshold["threshold"])
    bootstrap = group_bootstrap_intervals(test_rows, threshold["threshold"],
                                           iterations=bootstrap_iterations, seed=seed)
    latency = summarize_latency(test_rows)
    model_ids = sorted({row["model_id"] for row in rows})
    if len(model_ids) != 1: raise ValueError("one benchmark run must contain exactly one model_id")
    config = {"target_recall": target_recall, "bootstrap_iterations": bootstrap_iterations,
              "seed": seed, "threshold_selection_split": "validation",
              "test_split_used_for_threshold_selection": False, "bootstrap_unit": "group_id"}
    family_slices = summarize_family_slices(test_rows, threshold["threshold"])
    return {"benchmark_version": "m7-group-bootstrap-0.4.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_commit": source_commit.lower(), "model_id": model_ids[0],
            "dataset": {"dataset_id": manifest["dataset_id"], "release": manifest["release"],
                        "source_url": manifest["source_url"], "license": manifest["license"],
                        "license_verified": manifest["license_verified"],
                        "labels_verified": manifest["labels_verified"],
                        "license_review": manifest["license_review"],
                        "label_provenance": manifest["label_provenance"],
                        "manifest_schema_version": manifest["manifest_schema_version"],
                        "dataset_sha256": manifest["dataset_sha256"],
                        "manifest_sha256": manifest_hash, "feature_version": manifest["feature_version"],
                        "label_policy": manifest["label_policy"]},
            "input": {"predictions_sha256": sha256_file(predictions_path),
                      "prediction_source_commit": source_commit.lower(),
                      "samples_by_split": {name: len(by_split[name]) for name in SPLITS},
                      "groups_by_split": {name: len({row["group_id"] for row in by_split[name]}) for name in SPLITS},
                      "independent_groups_by_split_and_label": group_support},
            "configuration": config,
            "configuration_sha256": hashlib.sha256(json.dumps(config, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "runtime": {"python": platform.python_version(), "platform": platform.platform()},
            "threshold_selection": threshold,
            "held_out_test": {"metrics": test_metrics, "group_bootstrap": bootstrap,
                              "inference_latency": latency,
                              "family_slices": family_slices,
                              "interpretation": "Test metrics use a threshold selected on validation; family slices are descriptive and under-supported slices are withheld. Results are dataset- and split-specific, not production performance."},
            "split_integrity": {"group_disjoint": True, "train_validation_test_all_present": True,
                                "temporal_audit": temporal_audit,
                                "minimum_independent_groups_per_class_per_split": 2,
                                "independent_groups_by_split_and_label": group_support,
                                "test_used_for_model_or_threshold_selection": False}}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate one model on a manifest-approved, group-disjoint dataset.")
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--output", default="artifacts/benchmark/results.json")
    parser.add_argument("--target-recall", type=float, default=0.90)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = run_benchmark(args.predictions, args.manifest, source_commit=args.source_commit,
                           target_recall=args.target_recall, bootstrap_iterations=args.bootstrap, seed=args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(result["held_out_test"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
