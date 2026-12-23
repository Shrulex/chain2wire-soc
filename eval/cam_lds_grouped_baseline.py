"""Leakage-aware grouped CAM-LDS multi-label baseline experiment.

Reads the pinned filtered archive through its metadata manifest, excludes attacker-host
files, verifies every consumed member against SHA-256, and writes aggregate metrics only.
CAM-LDS is attack-only; this experiment does not estimate benign false-positive rates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import Normalizer
from sklearn.svm import LinearSVC

TECHNIQUE_ID_RE = re.compile(r"\bT\d{4}(?:\.\d{3})?\b", re.IGNORECASE)
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_STEP_BYTES = 8 * 1024 * 1024
BOOTSTRAP_SAMPLES = 500


def _label_bearing_wazuh(text: str, technique_names: set[str]) -> bool:
    if TECHNIQUE_ID_RE.search(text):
        return True
    lowered = text.casefold()
    return any(name and len(name) >= 8 and name.casefold() in lowered for name in technique_names)


def load_samples(
    archive_path: str | Path,
    manifest_path: str | Path,
) -> tuple[list[str], list[dict[str, float]], list[list[str]], list[str], dict[str, Any]]:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("dataset_id") != "cam-lds-v2":
        raise ValueError("step manifest is not CAM-LDS v2")
    steps = manifest.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("step manifest has no labelled steps")

    texts: list[str] = []
    structured: list[dict[str, float]] = []
    labels: list[list[str]] = []
    groups: list[str] = []
    audit: dict[str, Any] = {
        "steps_seen": 0,
        "attacker_host_files_excluded": 0,
        "wazuh_label_bearing_files_excluded": 0,
        "oversized_files_excluded": 0,
        "step_byte_limit_files_excluded": 0,
        "verified_files_read": 0,
        "verified_bytes_read": 0,
        "empty_text_steps": 0,
        "wazuh_label_scan": "ATT&CK ID/name scan; matching Wazuh files excluded from primary views",
    }

    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        for step in steps:
            step_key = step.get("step_key")
            group = step.get("scenario_variant")
            technique_ids = step.get("technique_ids")
            files = step.get("files")
            if not isinstance(step_key, str) or not isinstance(group, str):
                raise ValueError("step manifest has an invalid key or scenario group")
            if not isinstance(technique_ids, list) or not technique_ids:
                raise ValueError(f"step {step_key!r} has no technique labels")
            if not isinstance(files, list):
                raise ValueError(f"step {step_key!r} has no file inventory")
            audit["steps_seen"] += 1
            technique_names = {
                str(value) for value in (step.get("technique_names") or {}).values()
                if isinstance(value, str)
            }
            source_counts: Counter[str] = Counter()
            extension_counts: Counter[str] = Counter()
            pieces: list[str] = []
            bytes_for_step = 0

            for item in files:
                if not isinstance(item, dict):
                    raise ValueError(f"step {step_key!r} contains an invalid file entry")
                member = item.get("path")
                source = str(item.get("source", "other"))
                extension = str(item.get("extension", "[no_extension]"))
                is_attacker = item.get("is_attacker_host") is True
                size = item.get("size_bytes")
                expected_sha = item.get("sha256")
                if is_attacker:
                    audit["attacker_host_files_excluded"] += 1
                    continue
                if not isinstance(member, str) or member not in names:
                    raise ValueError(f"manifest member is absent from archive: {member!r}")
                if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                    raise ValueError(f"manifest member has invalid size: {member!r}")
                if size > MAX_MEMBER_BYTES:
                    audit["oversized_files_excluded"] += 1
                    continue
                if bytes_for_step + size > MAX_STEP_BYTES:
                    audit["step_byte_limit_files_excluded"] += 1
                    continue
                raw = archive.read(member)
                if len(raw) != size or hashlib.sha256(raw).hexdigest() != expected_sha:
                    raise ValueError(f"manifest SHA-256 or size mismatch for {member!r}")
                if b"\x00" in raw[:4096]:
                    continue
                decoded = raw.decode("utf-8", errors="replace")
                if source == "wazuh" and _label_bearing_wazuh(decoded, technique_names):
                    audit["wazuh_label_bearing_files_excluded"] += 1
                    continue
                # Do not include archive paths, scenario IDs, event IDs or attacker commands.
                cleaned = "\n".join(line.strip() for line in decoded.splitlines() if line.strip())
                if cleaned:
                    pieces.append(f"source_{source}\n{cleaned}")
                    source_counts[source] += 1
                    extension_counts[extension] += 1
                    bytes_for_step += size
                    audit["verified_files_read"] += 1
                    audit["verified_bytes_read"] += size

            text = "\n".join(pieces)
            if not text:
                audit["empty_text_steps"] += 1
            feature: dict[str, float] = {
                "victim_file_count": float(sum(source_counts.values())),
                "victim_bytes": float(bytes_for_step),
            }
            for source, count in source_counts.items():
                feature[f"source:{source}"] = float(count)
            for extension, count in extension_counts.items():
                feature[f"extension:{extension}"] = float(count)
            texts.append(text)
            structured.append(feature)
            labels.append(sorted(set(str(value) for value in technique_ids)))
            groups.append(group)

    if len(texts) != len(steps):
        raise RuntimeError("sample construction lost step rows")
    if len(set(groups)) < 2:
        raise ValueError("at least two scenario_variant groups are required")
    return texts, structured, labels, groups, audit


def _sklearn_sparse32(matrix: Any) -> Any:
    """Normalize CSR index buffers for scikit-learn's supported sparse ABI."""
    value = matrix.tocsr()
    if value.nnz >= 2**31 or value.shape[0] >= 2**31 or value.shape[1] >= 2**31:
        raise ValueError("sparse feature matrix exceeds the 32-bit index safety bound")
    value.indices = value.indices.astype(np.int32, copy=False)
    value.indptr = value.indptr.astype(np.int32, copy=False)
    return value


def _scores_for_view(
    train_matrix: Any,
    train_y: np.ndarray,
    test_matrix: Any,
    *,
    seed: int,
) -> tuple[np.ndarray, list[int]]:
    train_matrix = _sklearn_sparse32(train_matrix)
    test_matrix = _sklearn_sparse32(test_matrix)
    class_count = train_y.shape[1]
    scores = np.full((test_matrix.shape[0], class_count), -1_000_000.0, dtype=float)
    supported: list[int] = []
    for column in range(class_count):
        target = train_y[:, column]
        positives = int(target.sum())
        negatives = int(len(target) - positives)
        if positives == 0 or negatives == 0:
            continue
        model = LinearSVC(class_weight="balanced", random_state=seed, max_iter=5000)
        model.fit(train_matrix, target)
        scores[:, column] = model.decision_function(test_matrix)
        supported.append(column)
    return scores, supported


def _metrics(y_true: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    predicted = scores > 0
    p_micro, r_micro, f_micro, _ = precision_recall_fscore_support(
        y_true, predicted, average="micro", zero_division=0
    )
    p_macro, r_macro, f_macro, _ = precision_recall_fscore_support(
        y_true, predicted, average="macro", zero_division=0
    )
    p_sample, r_sample, f_sample, _ = precision_recall_fscore_support(
        y_true, predicted, average="samples", zero_division=0
    )
    top_hits: dict[str, list[float]] = {"1": [], "5": [], "10": []}
    reciprocal_ranks: list[float] = []
    for truth, row in zip(y_true, scores, strict=True):
        actual = np.flatnonzero(truth)
        if len(actual) == 0:
            continue
        ranking = np.argsort(-row)
        ranks = {int(label): rank + 1 for rank, label in enumerate(ranking)}
        best_rank = min(ranks[int(label)] for label in actual)
        reciprocal_ranks.append(1.0 / best_rank)
        for k in (1, 5, 10):
            top = set(int(value) for value in ranking[:k])
            top_hits[str(k)].append(len(top.intersection(int(value) for value in actual)) / len(actual))
    return {
        "micro_precision": float(p_micro),
        "micro_recall": float(r_micro),
        "micro_f1": float(f_micro),
        "macro_precision": float(p_macro),
        "macro_recall": float(r_macro),
        "macro_f1": float(f_macro),
        "sample_precision": float(p_sample),
        "sample_recall": float(r_sample),
        "sample_f1": float(f_sample),
        "top1_recall": float(np.mean(top_hits["1"])) if top_hits["1"] else 0.0,
        "top5_recall": float(np.mean(top_hits["5"])) if top_hits["5"] else 0.0,
        "top10_recall": float(np.mean(top_hits["10"])) if top_hits["10"] else 0.0,
        "mean_reciprocal_rank": float(np.mean(reciprocal_ranks)) if reciprocal_ranks else 0.0,
    }


def _micro_macro_f1_fast(y_true: np.ndarray, scores: np.ndarray) -> tuple[float, float]:
    """Vectorized micro/macro F1 for bootstrap resamples; skips ranking work."""
    truth = y_true.astype(bool, copy=False)
    predicted = scores > 0
    tp = np.logical_and(truth, predicted).sum(axis=0, dtype=np.int64)
    fp = np.logical_and(~truth, predicted).sum(axis=0, dtype=np.int64)
    fn = np.logical_and(truth, ~predicted).sum(axis=0, dtype=np.int64)
    micro_denominator = int(2 * tp.sum() + fp.sum() + fn.sum())
    micro_f1 = float((2 * tp.sum()) / micro_denominator) if micro_denominator else 0.0
    per_label_denominator = 2 * tp + fp + fn
    per_label_f1 = np.divide(
        2 * tp,
        per_label_denominator,
        out=np.zeros_like(tp, dtype=float),
        where=per_label_denominator > 0,
    )
    return micro_f1, float(np.mean(per_label_f1))


def _group_bootstrap_ci(
    y_true: np.ndarray,
    scores: np.ndarray,
    groups: list[str],
    *,
    seed: int,
    samples: int = BOOTSTRAP_SAMPLES,
) -> dict[str, dict[str, float]]:
    unique_groups = np.array(sorted(set(groups)), dtype=object)
    rng = np.random.default_rng(seed)
    by_group = {group: np.flatnonzero(np.asarray(groups, dtype=object) == group) for group in unique_groups}
    values: dict[str, list[float]] = {"micro_f1": [], "macro_f1": []}
    for _ in range(samples):
        draw = rng.choice(unique_groups, size=len(unique_groups), replace=True)
        indices = np.concatenate([by_group[group] for group in draw])
        micro_f1, macro_f1 = _micro_macro_f1_fast(y_true[indices], scores[indices])
        values["micro_f1"].append(micro_f1)
        values["macro_f1"].append(macro_f1)
    return {
        key: {
            "lower_95": float(np.percentile(items, 2.5)),
            "upper_95": float(np.percentile(items, 97.5)),
            "bootstrap_samples": int(samples),
        }
        for key, items in values.items()
    }


def run_grouped_baseline(
    archive_path: str | Path,
    manifest_path: str | Path,
    *,
    folds: int = 5,
    seed: int = 42,
    bootstrap_samples: int = BOOTSTRAP_SAMPLES,
) -> dict[str, Any]:
    texts, structured, label_lists, groups, audit = load_samples(archive_path, manifest_path)
    classes = sorted({label for labels in label_lists for label in labels})
    class_index = {label: index for index, label in enumerate(classes)}
    y = np.zeros((len(label_lists), len(classes)), dtype=np.int8)
    for row, labels in enumerate(label_lists):
        for label in labels:
            y[row, class_index[label]] = 1

    unique_groups = sorted(set(groups))
    if folds < 2 or folds > len(unique_groups):
        raise ValueError(f"folds must be between 2 and {len(unique_groups)} scenario groups")
    splitter = GroupKFold(n_splits=folds)
    model_names = ("text_only", "structured_only", "combined")
    out_of_fold = {
        name: np.full((len(texts), len(classes)), -1_000_000.0, dtype=float)
        for name in model_names
    }
    fold_reports: list[dict[str, Any]] = []
    for fold_number, (train_index, test_index) in enumerate(
        splitter.split(np.zeros(len(texts)), y, groups), start=1
    ):
        train_groups = {groups[index] for index in train_index}
        test_groups = {groups[index] for index in test_index}
        if train_groups.intersection(test_groups):
            raise RuntimeError("scenario_variant leakage detected between train and test")
        text_vectorizer = TfidfVectorizer(
            min_df=2, max_features=60_000, ngram_range=(1, 2), sublinear_tf=True,
            token_pattern=r"(?u)\b\w+\b",
        )
        x_text_train = text_vectorizer.fit_transform([texts[index] for index in train_index])
        x_text_test = text_vectorizer.transform([texts[index] for index in test_index])
        structured_vectorizer = DictVectorizer(sparse=True)
        x_struct_train = structured_vectorizer.fit_transform([structured[index] for index in train_index])
        x_struct_test = structured_vectorizer.transform([structured[index] for index in test_index])
        # Normalize each row so byte/file counts cannot swamp the TF-IDF block.
        structured_normalizer = Normalizer(norm="l2")
        x_struct_train = structured_normalizer.fit_transform(x_struct_train)
        x_struct_test = structured_normalizer.transform(x_struct_test)
        x_combined_train = hstack([x_text_train, x_struct_train]).tocsr()
        x_combined_test = hstack([x_text_test, x_struct_test]).tocsr()
        combined_normalizer = Normalizer(norm="l2")
        x_combined_train = combined_normalizer.fit_transform(x_combined_train)
        x_combined_test = combined_normalizer.transform(x_combined_test)
        views = {
            "text_only": (x_text_train, x_text_test),
            "structured_only": (x_struct_train, x_struct_test),
            "combined": (x_combined_train, x_combined_test),
        }
        fold_supported: dict[str, int] = {}
        for name, (train_matrix, test_matrix) in views.items():
            scores, supported = _scores_for_view(
                train_matrix, y[train_index], test_matrix, seed=seed + fold_number
            )
            out_of_fold[name][test_index] = scores
            fold_supported[name] = len(supported)
        train_positive_counts = y[train_index].sum(axis=0)
        test_positive_counts = y[test_index].sum(axis=0)
        absent_training_labels = [
            classes[index] for index in range(len(classes))
            if train_positive_counts[index] == 0 and test_positive_counts[index] > 0
        ]
        fold_reports.append({
            "fold": fold_number,
            "train_step_count": int(len(train_index)),
            "test_step_count": int(len(test_index)),
            "train_scenario_groups": sorted(train_groups),
            "test_scenario_groups": sorted(test_groups),
            "supported_label_count": fold_supported,
            "test_positive_label_count": int(y[test_index].sum()),
            "test_labels_absent_from_training": absent_training_labels,
        })

    results: dict[str, Any] = {}
    for name in model_names:
        results[name] = {
            "metrics": _metrics(y, out_of_fold[name]),
            "group_bootstrap_95_ci": _group_bootstrap_ci(
                y, out_of_fold[name], groups, seed=seed, samples=bootstrap_samples
            ),
        }
    zero_scores = np.full_like(out_of_fold["text_only"], -1.0)
    zero_metrics = _metrics(y, zero_scores)
    for ranking_metric in ("top1_recall", "top5_recall", "top10_recall", "mean_reciprocal_rank"):
        zero_metrics.pop(ranking_metric, None)
    results["zero_prediction_baseline"] = {
        "metrics": zero_metrics,
        "ranking_metrics": "not_applicable_for_zero-score_baseline",
    }

    combined_predictions = out_of_fold["combined"] > 0
    per_label = []
    p, r, f, support = precision_recall_fscore_support(
        y, combined_predictions, average=None, zero_division=0
    )
    for index, label in enumerate(classes):
        per_label.append({
            "technique_id": label,
            "support": int(support[index]),
            "precision": float(p[index]),
            "recall": float(r[index]),
            "f1": float(f[index]),
        })
    return {
        "experiment": "cam-lds-v2-grouped-multilabel-baseline-0.1.0",
        "dataset_id": "cam-lds-v2",
        "evaluation_unit": "labelled step folder",
        "split": {
            "method": "GroupKFold",
            "group_key": "scenario_variant",
            "fold_count": folds,
            "scenario_group_count": len(unique_groups),
            "step_count": len(texts),
            "class_count": len(classes),
            "group_disjoint_per_fold": True,
            "seed": seed,
        },
        "feature_policy": {
            "text": "victim-host log contents only; no archive paths, step IDs, event IDs or attacker-host files",
            "structured": "victim-host source and extension counts plus file/byte counts; L2-normalized per sample",
            "combined_scaling": "TF-IDF text and L2-normalized structured blocks concatenated, then row-normalized to unit L2 norm",
            "wazuh": "exclude individual Wazuh files containing ATT&CK IDs or known technique names",
            "preprocessing": "TF-IDF fitted within each training fold",
        },
        "audit": audit,
        "folds": fold_reports,
        "results": results,
        "combined_per_technique": per_label,
        "interpretation_boundary": (
            "CAM-LDS is attack-only. This grouped experiment evaluates attack-step technique "
            "ranking/classification only; it cannot estimate benign false-positive rate, "
            "specificity, benign accuracy or production IDS effectiveness. Results are "
            "testbed-specific and do not prove the project thesis about provenance correlation."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--step-manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--bootstrap-samples", type=int, default=BOOTSTRAP_SAMPLES)
    args = parser.parse_args()
    report = run_grouped_baseline(
        args.archive,
        args.step_manifest,
        folds=args.folds,
        seed=args.seed,
        bootstrap_samples=args.bootstrap_samples,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "cam_lds_grouped_baseline_complete",
        "step_count": report["split"]["step_count"],
        "scenario_group_count": report["split"]["scenario_group_count"],
        "fold_count": report["split"]["fold_count"],
        "results": {name: value["metrics"] for name, value in report["results"].items()},
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
