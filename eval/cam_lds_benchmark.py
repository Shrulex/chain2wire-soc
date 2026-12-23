"""CPU-only, leakage-aware CAM-LDS multi-label technique benchmark.

The sample unit is one filtered manifestation step folder. Attacker-side command logs
are excluded from primary features. The script reports host-only, Wazuh-only,
combined and structured-source views under variant-, step-template- and scenario-
grouped splits. It emits metrics only; no raw log text or model weights are retained.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import sklearn
from sklearn.feature_extraction import DictVectorizer, TfidfVectorizer
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.svm import LinearSVC

TECHNIQUE_RE = re.compile(r"\bT\d{4}(?:\.\d{3})?\b", re.IGNORECASE)
MITRE_KEY_RE = re.compile(r"""["']?(?:mitre|technique(?:_id|_name)?)["']?\s*:""", re.IGNORECASE)
TIMESTAMP_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b"
)
IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
MAC_RE = re.compile(r"\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b", re.IGNORECASE)
UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)
LONG_HEX_RE = re.compile(r"\b[0-9a-f]{16,}\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"\b\d+\b")
MAX_FILE_TEXT_BYTES = 512 * 1024
MAX_STEP_TEXT_BYTES = 2 * 1024 * 1024
MAX_FEATURES = 25_000
RANDOM_SEED = 42


def normalize_log_text(text: str) -> str:
    text = TECHNIQUE_RE.sub(" attackid ", text)
    text = TIMESTAMP_RE.sub(" timestamp ", text)
    text = UUID_RE.sub(" uuid ", text)
    text = MAC_RE.sub(" macaddr ", text)
    text = IPV4_RE.sub(" ipaddr ", text)
    text = LONG_HEX_RE.sub(" hashvalue ", text)
    text = NUMBER_RE.sub(" number ", text)
    return re.sub(r"\s+", " ", text.lower()).strip()


def _read_prefix(archive: zipfile.ZipFile, member: str, limit: int) -> tuple[str, bool, bool]:
    with archive.open(member, "r") as stream:
        raw = stream.read(limit + 1)
    truncated = len(raw) > limit
    raw = raw[:limit]
    if not raw:
        return "", truncated, False
    if raw.count(b"\x00") > max(8, len(raw) // 20):
        return "", truncated, True
    return raw.decode("utf-8", errors="replace"), truncated, False


def _nested_mitre_key_count(text: str) -> int:
    return len(MITRE_KEY_RE.findall(text))


def build_step_features(
    archive_path: str | Path,
    manifest_path: str | Path,
) -> tuple[dict[str, list[Any]], dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    archive_path = Path(archive_path)
    manifest_path = Path(manifest_path)
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    archive_sha = hashlib.sha256()
    with archive_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            archive_sha.update(chunk)
    if archive_sha.hexdigest() != manifest.get("source_archive_sha256"):
        raise ValueError("benchmark archive SHA-256 does not match the step manifest")

    docs: dict[str, list[Any]] = {
        "host_text": [],
        "wazuh_text": [],
        "combined_text": [],
        "structured": [],
    }
    labels_subtechnique: list[list[str]] = []
    labels_top_level: list[list[str]] = []
    groups_variant: list[str] = []
    groups_template: list[str] = []
    groups_scenario: list[str] = []
    step_keys: list[str] = []

    source_audit: dict[str, Counter[str]] = defaultdict(Counter)
    host_audit: dict[str, Counter[str]] = defaultdict(Counter)
    truncated_files = 0
    binary_files = 0
    full_file_hash_verified = 0
    step_text_truncated = 0
    duplicate_files_skipped = 0
    total_feature_text_bytes = 0

    with zipfile.ZipFile(archive_path) as archive:
        for step in manifest["steps"]:
            step_key = step["step_key"]
            label_ids = set(step["technique_ids"])
            host_parts: list[str] = []
            wazuh_parts: list[str] = []
            combined_parts: list[str] = []
            structured: Counter[str] = Counter()
            seen_hashes: set[str] = set()
            step_bytes_used = 0
            step_truncated = False

            for file_entry in step["files"]:
                if file_entry["sha256"] in seen_hashes:
                    duplicate_files_skipped += 1
                    continue
                seen_hashes.add(file_entry["sha256"])
                member = file_entry["path"]
                source = file_entry["source"]
                host_group = file_entry["host_path_group"]
                is_attacker = bool(file_entry.get("is_attacker_host", False))
                remaining = max(0, MAX_STEP_TEXT_BYTES - step_bytes_used)
                read_limit = min(MAX_FILE_TEXT_BYTES, remaining)
                if read_limit <= 0:
                    step_truncated = True
                    truncated_files += 1
                    continue
                text, truncated, is_binary = _read_prefix(archive, member, read_limit)
                if truncated:
                    truncated_files += 1
                    step_truncated = True
                if is_binary:
                    binary_files += 1
                    continue
                raw_bytes = text.encode("utf-8", errors="ignore")
                step_bytes_used += len(raw_bytes)
                total_feature_text_bytes += len(raw_bytes)

                found_ids = {item.upper() for item in TECHNIQUE_RE.findall(text)}
                source_audit[source]["files_scanned"] += 1
                source_audit[source]["files_with_technique_ids"] += int(bool(found_ids))
                source_audit[source]["technique_id_token_count"] += len(found_ids)
                direct_matches = found_ids & label_ids
                source_audit[source]["files_with_step_label_ids"] += int(bool(direct_matches))
                source_audit[source]["step_label_id_match_count"] += len(direct_matches)
                source_audit[source]["files_with_mitre_or_technique_keys"] += int(
                    _nested_mitre_key_count(text) > 0
                )
                host_audit[host_group]["files_scanned"] += 1
                host_audit[host_group]["files_with_step_label_ids"] += int(bool(direct_matches))
                host_audit[host_group]["step_label_id_match_count"] += len(direct_matches)

                # Attacker command-side logs are retained in the audit but excluded from all features.
                if is_attacker:
                    continue

                if source != "wazuh":
                    structured[f"source::{source}"] += 1
                    structured[f"host::{host_group}"] += 1
                    structured[f"extension::{file_entry['extension']}"] += 1
                    structured[f"source_host::{source}::{host_group}"] += 1
                normalized = normalize_log_text(text)
                if not normalized:
                    continue
                tagged = f"source_{source} host_{host_group} {normalized}"
                combined_parts.append(tagged)
                if source == "wazuh":
                    wazuh_parts.append(tagged)
                else:
                    host_parts.append(tagged)

            if step_truncated:
                step_text_truncated += 1
            structured["step_file_count"] = sum(
                1 for item in step["files"] if not item.get("is_attacker_host", False)
            )
            structured["step_text_bytes"] = step_bytes_used
            structured["unique_step_file_count"] = len(seen_hashes)
            docs["host_text"].append(" ".join(host_parts) or "empty_step")
            docs["wazuh_text"].append(" ".join(wazuh_parts) or "empty_step")
            docs["combined_text"].append(" ".join(combined_parts) or "empty_step")
            docs["structured"].append(dict(structured))
            labels_subtechnique.append(list(step["technique_ids"]))
            labels_top_level.append(list(step["top_level_technique_ids"]))
            groups_variant.append(step["scenario_variant"])
            groups_template.append(f"{step['scenario_id']}-{step['event_id']}")
            groups_scenario.append(step["scenario_id"])
            step_keys.append(step_key)

    label_cardinality = Counter(len(labels) for labels in labels_subtechnique)
    leakage_audit = {
        "by_source": {key: dict(value) for key, value in sorted(source_audit.items())},
        "by_host_path_group": {key: dict(value) for key, value in sorted(host_audit.items())},
        "attacker_host_excluded_from_features": True,
        "wazuh_excluded_from_primary_host_text": True,
        "wazuh_in_combined_and_wazuh_only_ablation": True,
        "direct_label_token_sources": sorted(
            key for key, value in source_audit.items()
            if value["step_label_id_match_count"] > 0
            or value["files_with_mitre_or_technique_keys"] > 0
        ),
    }
    feature_audit = {
        "step_count": len(step_keys),
        "label_cardinality_distribution": dict(sorted(label_cardinality.items())),
        "high_cardinality_step_keys": [
            step_keys[index]
            for index, labels in enumerate(labels_subtechnique)
            if len(labels) >= 10
        ],
        "truncated_file_count": truncated_files,
        "steps_with_truncated_text": step_text_truncated,
        "binary_file_count_skipped": binary_files,
        "duplicate_files_skipped_within_steps": duplicate_files_skipped,
        "full_file_hash_verified_from_feature_read": full_file_hash_verified,
        "feature_text_bytes_read": total_feature_text_bytes,
        "feature_text_limits": {
            "max_file_bytes": MAX_FILE_TEXT_BYTES,
            "max_step_bytes": MAX_STEP_TEXT_BYTES,
        },
    }
    groups = {
        "variant": groups_variant,
        "step_template": groups_template,
        "scenario": groups_scenario,
    }
    labels = {
        "subtechnique": labels_subtechnique,
        "top_level": labels_top_level,
    }
    return docs, groups, labels, {
        "feature_audit": feature_audit,
        "label_leakage_audit": leakage_audit,
        "step_keys": step_keys,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "archive_sha256": archive_sha.hexdigest(),
    }


def _make_splits(protocol: str, groups: list[str]):
    unique_groups = sorted(set(groups))
    if protocol == "leave_one_scenario_out":
        splitter = LeaveOneGroupOut()
    elif protocol in {"variant_group_5fold", "step_template_group_5fold"}:
        if len(unique_groups) < 2:
            raise ValueError(f"not enough groups for {protocol}")
        splitter = GroupKFold(n_splits=min(5, len(unique_groups)))
    else:
        raise ValueError(f"unknown split protocol: {protocol}")
    dummy_x = np.zeros((len(groups), 1))
    dummy_y = np.zeros((len(groups), 1))
    return list(splitter.split(dummy_x, dummy_y, groups=np.asarray(groups)))


def _ranking_metrics(scores: np.ndarray, y_true: np.ndarray) -> dict[str, float]:
    order = np.argsort(scores, axis=1)[:, ::-1]
    topk: dict[str, float] = {}
    for k in (1, 5, 10):
        k_eff = min(k, scores.shape[1])
        hits = []
        for row in range(scores.shape[0]):
            hits.append(bool(np.any(y_true[row, order[row, :k_eff]])))
        topk[f"top_{k}"] = float(np.mean(hits)) if hits else 0.0
    reciprocal_ranks = []
    for row in range(scores.shape[0]):
        true_positions = np.flatnonzero(y_true[row, order[row]] > 0)
        reciprocal_ranks.append(1.0 / (int(true_positions[0]) + 1) if len(true_positions) else 0.0)
    topk["mrr"] = float(np.mean(reciprocal_ranks)) if reciprocal_ranks else 0.0
    return topk


def _evaluate_fold(
    x_train,
    x_test,
    train_labels: list[list[str]],
    test_labels: list[list[str]],
    all_classes: list[str],
) -> dict[str, Any]:
    from sklearn.preprocessing import MultiLabelBinarizer

    mlb = MultiLabelBinarizer(classes=all_classes)
    y_train = mlb.fit_transform(train_labels)
    y_test = mlb.transform(test_labels)
    classifier = OneVsRestClassifier(
        LinearSVC(C=1.0, class_weight="balanced", max_iter=5000, random_state=RANDOM_SEED),
        n_jobs=1,
    )
    classifier.fit(x_train, y_train)
    scores = np.asarray(classifier.decision_function(x_test))
    if scores.ndim == 1:
        scores = scores.reshape(-1, 1)
    y_pred = (scores >= 0).astype(int)

    train_support = y_train.sum(axis=0)
    test_support = y_test.sum(axis=0)
    supported = (train_support > 0) & (test_support > 0)
    test_true_labels = int(y_test.sum())
    seen_true_labels = int(y_test[:, train_support > 0].sum()) if np.any(train_support > 0) else 0
    result = {
        "test_samples": int(y_test.shape[0]),
        "train_samples": int(y_train.shape[0]),
        "micro_f1": float(f1_score(y_test, y_pred, average="micro", zero_division=0)),
        "macro_f1_all_labels": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "macro_f1_supported_labels": (
            float(f1_score(y_test[:, supported], y_pred[:, supported], average="macro", zero_division=0))
            if np.any(supported) else 0.0
        ),
        "sample_f1": float(f1_score(y_test, y_pred, average="samples", zero_division=0)),
        "micro_precision": float(precision_score(y_test, y_pred, average="micro", zero_division=0)),
        "micro_recall": float(recall_score(y_test, y_pred, average="micro", zero_division=0)),
        "test_true_label_instances": test_true_labels,
        "test_label_instances_seen_in_train": seen_true_labels,
        "test_label_instance_coverage": seen_true_labels / test_true_labels if test_true_labels else 0.0,
        "unseen_test_label_count": int(np.sum((test_support > 0) & (train_support == 0))),
        "supported_label_count": int(np.sum(supported)),
    }
    result.update(_ranking_metrics(scores, y_test))
    return result


def _aggregate_folds(folds: list[dict[str, Any]]) -> dict[str, Any]:
    numeric_keys = [
        "micro_f1", "macro_f1_all_labels", "macro_f1_supported_labels", "sample_f1",
        "micro_precision", "micro_recall", "test_label_instance_coverage",
        "top_1", "top_5", "top_10", "mrr",
    ]
    aggregate = {}
    for key in numeric_keys:
        values = [float(fold[key]) for fold in folds]
        aggregate[key] = {
            "mean": float(np.mean(values)) if values else 0.0,
            "std": float(np.std(values)) if values else 0.0,
        }
    return aggregate


def run_benchmark(
    archive_path: str | Path,
    manifest_path: str | Path,
    *,
    include_step_template: bool = True,
    include_scenario_loso: bool = True,
) -> dict[str, Any]:
    docs, groups, labels, audit = build_step_features(archive_path, manifest_path)
    label_support = {
        level: dict(sorted(Counter(label for row in rows for label in set(row)).items()))
        for level, rows in labels.items()
    }
    rare_support = {
        level: sorted(key for key, count in counts.items() if count < 5)
        for level, counts in label_support.items()
    }

    protocols: dict[str, list[str]] = {
        "variant_group_5fold": ["variant"],
    }
    if include_step_template:
        protocols["step_template_group_5fold"] = ["step_template"]
    if include_scenario_loso:
        protocols["leave_one_scenario_out"] = ["scenario"]

    feature_protocols = {
        "host_text": ["variant_group_5fold", "step_template_group_5fold", "leave_one_scenario_out"],
        "structured": ["variant_group_5fold", "step_template_group_5fold"],
        "combined_text": ["variant_group_5fold", "leave_one_scenario_out"],
        "wazuh_text": ["variant_group_5fold"],
    }
    evaluations = []
    for feature_view, allowed_protocols in feature_protocols.items():
        for protocol in allowed_protocols:
            if protocol not in protocols:
                continue
            group_name = protocols[protocol][0]
            split_groups = groups[group_name]
            splits = _make_splits(protocol, split_groups)
            for label_level, label_rows in labels.items():
                all_classes = sorted(label_support[label_level])
                fold_results = []
                for fold_index, (train_idx, test_idx) in enumerate(splits, start=1):
                    if feature_view == "structured":
                        vectorizer = DictVectorizer(sparse=True)
                        x_train = vectorizer.fit_transform([docs[feature_view][i] for i in train_idx])
                        x_test = vectorizer.transform([docs[feature_view][i] for i in test_idx])
                    else:
                        vectorizer = TfidfVectorizer(
                            lowercase=True,
                            ngram_range=(1, 2),
                            min_df=2,
                            max_df=0.98,
                            max_features=MAX_FEATURES,
                            sublinear_tf=True,
                            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9_]{1,}\b",
                        )
                        train_docs = [docs[feature_view][i] for i in train_idx]
                        test_docs = [docs[feature_view][i] for i in test_idx]
                        try:
                            x_train = vectorizer.fit_transform(train_docs)
                            x_test = vectorizer.transform(test_docs)
                        except ValueError as exc:
                            if "empty vocabulary" in str(exc).lower():
                                fold_results.append({
                                    "fold": fold_index,
                                    "error": "empty vocabulary",
                                    "test_samples": len(test_idx),
                                })
                                continue
                            raise
                    result = _evaluate_fold(
                        x_train,
                        x_test,
                        [label_rows[i] for i in train_idx],
                        [label_rows[i] for i in test_idx],
                        all_classes,
                    )
                    result.update({
                        "fold": fold_index,
                        "train_group_count": len(set(split_groups[i] for i in train_idx)),
                        "test_group_count": len(set(split_groups[i] for i in test_idx)),
                        "feature_count": int(x_train.shape[1]),
                    })
                    fold_results.append(result)
                valid_folds = [item for item in fold_results if "micro_f1" in item]
                evaluations.append({
                    "feature_view": feature_view,
                    "split_protocol": protocol,
                    "label_level": label_level,
                    "fold_count": len(fold_results),
                    "aggregate": _aggregate_folds(valid_folds),
                    "folds": fold_results,
                    "interpretation": (
                        "combined_text and wazuh_text are leakage-sensitive ablations; "
                        "host_text excludes attacker and Wazuh. structured features exclude "
                        "attacker-side files."
                    ),
                })

    return {
        "benchmark_version": "cam-lds-multilabel-benchmark-0.1.0",
        "dataset_id": "cam-lds-v2",
        "archive_sha256": audit["archive_sha256"],
        "manifest_sha256": audit["manifest_sha256"],
        "software": {
            "python": sys.version.split()[0],
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
        },
        "feature_audit": audit["feature_audit"],
        "label_leakage_audit": audit["label_leakage_audit"],
        "label_cardinality_and_support": {
            "label_cardinality_distribution": audit["feature_audit"]["label_cardinality_distribution"],
            "support_by_level": label_support,
            "rare_labels_support_below_five": rare_support,
        },
        "evaluations": evaluations,
        "reproducibility": {
            "random_seed": RANDOM_SEED,
            "classifier": "OneVsRestClassifier(LinearSVC(C=1.0,class_weight=balanced,max_iter=5000))",
            "text_vectorizer": {
                "type": "TF-IDF",
                "ngram_range": [1, 2],
                "max_features": MAX_FEATURES,
                "min_df": 2,
                "max_df": 0.98,
            },
            "grouping": {
                "variant": "scenario_variant",
                "step_template": "scenario_id-event_id",
                "scenario": "scenario_id",
            },
        },
        "interpretation_boundary": (
            "This is attack-step technique classification on a selected controlled testbed corpus. "
            "The step label is not an event-level assertion for every line in the folder. The corpus "
            "contains no benign-user simulation and cannot support FPR, specificity or benign accuracy. "
            "No production detection-effectiveness claim follows from these results."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--skip-step-template", action="store_true")
    parser.add_argument("--skip-scenario-loso", action="store_true")
    args = parser.parse_args()
    report = run_benchmark(
        args.archive,
        args.manifest,
        include_step_template=not args.skip_step_template,
        include_scenario_loso=not args.skip_scenario_loso,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "cam_lds_multilabel_benchmark_completed",
        "evaluations": len(report["evaluations"]),
        "steps": report["feature_audit"]["step_count"],
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
