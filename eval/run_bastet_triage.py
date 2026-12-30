"""Local open-weight LLM text-only vs Investigate–Challenge–Judge triage.

Task: predict the single primary vulnerability taxonomy tag for expert-labelled
Bastet audit findings. Rows with multiple tags are excluded to avoid silently
inventing a primary label. Splits are disjoint by repo_path. Only description
and detail text are prompted; labels, severity, comments, repo identifiers and
source code are not. The dataset is CC BY-NC 4.0 and used for academic research.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import gdown
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import LinearSVC
from transformers import AutoModelForCausalLM, AutoTokenizer

FOLDER_URL = "https://drive.google.com/drive/folders/1b3jp6SaNehX4ccZbrmbqeBUoXijXTOmz"
MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
MODEL_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
TARGET_TAGS = (
    "DoS", "Input Validation", "Access Control", "Oracle", "Slippage",
    "Arithmetic", "Logic error", "Chainlink", "Accounting Error",
    "Reentrancy", "ERC4626", "Governance",
)
OUTPUT = Path("artifacts/bastet-triage")


def _clean_text(description: str, detail: str) -> str:
    import html

    text = html.unescape(f"{description or ''}\n{detail or ''}")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(
        r"(?im)^\s*(?:severity|tag|subtag|classification)\s*[:=].*$",
        " ",
        text,
    )
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:4000]


def load_annotated_rows(root: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    entries = gdown.download_folder(
        url=FOLDER_URL, output=str(root), quiet=True,
        use_cookies=False, remaining_ok=True, skip_download=True,
    )
    csv_entry = next(
        (entry for entry in (entries or []) if entry.path.lower().endswith(".csv")),
        None,
    )
    if csv_entry is None:
        raise RuntimeError("Bastet public Drive folder did not expose its annotation CSV")
    csv_path = root / csv_entry.path
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    downloaded = gdown.download(
        id=csv_entry.id, output=str(csv_path), quiet=True, use_cookies=False,
    )
    if not downloaded or not csv_path.is_file():
        raise RuntimeError("Bastet annotation CSV could not be downloaded")
    frame = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    required = {"Property", "repo_path", "tag", "description", "detail"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise RuntimeError(f"Bastet CSV missing required columns: {missing}")
    frame["tag"] = frame["tag"].fillna("").astype(str).str.strip()
    frame["repo_path"] = frame["repo_path"].fillna("").astype(str).str.strip()
    frame["text"] = [
        _clean_text(description, detail)
        for description, detail in zip(frame["description"], frame["detail"])
    ]
    all_tagged = frame.loc[frame["tag"] != ""].copy()
    frame["tag_list"] = frame["tag"].apply(
        lambda value: [part.strip() for part in value.split(",") if part.strip()]
    )
    single = frame.loc[
        frame["tag_list"].map(len).eq(1)
        & frame["repo_path"].ne("")
        & frame["text"].str.len().ge(80)
    ].copy()
    single["label"] = single["tag_list"].map(lambda value: value[0])
    class_counts = Counter(single["label"])
    group_counts = {
        label: int(single.loc[single["label"] == label, "repo_path"].nunique())
        for label in sorted(class_counts)
    }
    eligible_tags = [
        label for label in TARGET_TAGS
        if class_counts.get(label, 0) >= 20 and group_counts.get(label, 0) >= 10
    ]
    if len(eligible_tags) < 3:
        raise RuntimeError(
            "Insufficient single-tag expert-labelled support across independent repos: "
            + json.dumps({"class_counts": dict(class_counts), "group_counts": group_counts})
        )
    selected = single.loc[single["label"].isin(eligible_tags)].reset_index(drop=True)
    meta = {
        "source_csv": csv_path.name,
        "source_csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "total_csv_rows": int(len(frame)),
        "tag_labelled_rows": int(len(all_tagged)),
        "single_tag_rows_with_text_and_repo": int(len(single)),
        "selected_rows": int(len(selected)),
        "selected_tags": eligible_tags,
        "selected_tag_counts": dict(Counter(selected["label"])),
        "selected_repo_group_counts": {
            label: int(selected.loc[selected["label"] == label, "repo_path"].nunique())
            for label in eligible_tags
        },
        "multi_tag_rows_excluded": int((frame["tag_list"].map(len) > 1).sum()),
        "empty_text_or_repo_rows_excluded": int(
            (frame["tag_list"].map(len).eq(1) & (frame["repo_path"].eq("") | frame["text"].str.len().lt(80))).sum()
        ),
        "paper_reported_expert_annotations": 849,
        "observed_tag_labelled_rows_in_downloaded_csv": int(len(all_tagged)),
        "annotation_count_discrepancy": (
            "The paper reports 849 expert-labelled findings; this downloaded CSV exposes "
            f"{len(all_tagged)} rows with non-empty tag fields. The experiment uses only "
            "the observed eligible single-tag rows and does not infer missing annotations."
        ),
        "reviewed_status_nonempty_rows": int(
            (frame["reviewed_status"].fillna("").astype(str).str.strip() != "").sum()
        ) if "reviewed_status" in frame.columns else None,
    }
    return selected, meta


def _group_split(frame: pd.DataFrame, labels: np.ndarray):
    groups = frame["repo_path"].to_numpy()
    classes = sorted(set(labels))
    for seed in range(42, 82):
        splitter = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=seed)
        folds = list(splitter.split(np.zeros(len(labels)), labels, groups))
        test = folds[0][1]
        validation = folds[1][1]
        train = np.setdiff1d(np.arange(len(labels)), np.concatenate([test, validation]))
        if all(set(labels[indexes]) == set(classes) for indexes in (train, validation, test)):
            if (
                not (set(groups[train]) & set(groups[validation]))
                and not (set(groups[train]) & set(groups[test]))
                and not (set(groups[validation]) & set(groups[test]))
            ):
                return train, validation, test, seed
    raise RuntimeError("could not find a 4-fold repo-disjoint split containing every selected tag")


def _group_oof_splits(frame: pd.DataFrame, labels: np.ndarray):
    """Return four outer group-disjoint folds; each row is test exactly once."""
    groups = frame["repo_path"].to_numpy()
    classes = set(labels)
    indexes = np.arange(len(labels))
    for seed in range(42, 82):
        splitter = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=seed)
        folds = list(splitter.split(np.zeros(len(labels)), labels, groups))
        tested = np.concatenate([test for _, test in folds])
        if len(tested) != len(indexes) or set(tested.tolist()) != set(indexes.tolist()):
            continue
        if len(np.unique(tested)) != len(indexes):
            continue
        valid = True
        for train_idx, test_idx in folds:
            if set(groups[train_idx]) & set(groups[test_idx]):
                valid = False
                break
            if set(labels[train_idx]) != classes:
                valid = False
                break
        if valid:
            return folds, seed
    raise RuntimeError("could not construct four repo-disjoint OOF folds with every class in each training partition")


def _metrics(y_true: np.ndarray, y_pred: np.ndarray, labels: list[str]) -> dict[str, Any]:
    abstain = np.asarray(y_pred) == "ABSTAIN"
    covered = ~abstain
    return {
        "n": int(len(y_true)),
        "accuracy_all_cases_abstain_is_error": float(accuracy_score(y_true, y_pred)),
        "macro_f1_all_cases": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "coverage": float(np.mean(covered)),
        "human_review_rate": float(np.mean(abstain)),
        "selective_accuracy": float(accuracy_score(y_true[covered], y_pred[covered])) if covered.any() else None,
        "selective_macro_f1": float(
            f1_score(y_true[covered], y_pred[covered], labels=labels, average="macro", zero_division=0)
        ) if covered.any() else None,
        "per_class": {
            label: {
                "precision": float(p), "recall": float(r), "f1": float(f),
                "support": int(s),
            }
            for label, p, r, f, s in zip(
                labels,
                *precision_recall_fscore_support(
                    y_true, y_pred, labels=labels, zero_division=0,
                ),
            )
        },
    }



def _confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray, labels: list[str]) -> dict[str, Any]:
    """Return row=true, column=predicted counts including abstention."""
    ordered = [*labels, "ABSTAIN"]
    true_values = np.asarray(y_true, dtype=str)
    predicted_values = np.asarray(y_pred, dtype=str)
    matrix = [
        [int(np.sum((true_values == actual) & (predicted_values == predicted))) for predicted in ordered]
        for actual in labels
    ]
    return {
        "labels_true_rows_predicted_columns": ordered,
        "counts": matrix,
        "prediction_distribution": {
            label: int(np.sum(predicted_values == label)) for label in ordered
        },
    }

def _group_bootstrap(
    y_true: np.ndarray, y_pred: np.ndarray, groups: np.ndarray,
    labels: list[str], *, seed: int = 42, samples: int = 500,
) -> dict[str, dict[str, float]]:
    rng = np.random.default_rng(seed)
    unique = np.unique(groups)
    indexes = {group: np.flatnonzero(groups == group) for group in unique}
    series: dict[str, list[float]] = {"accuracy": [], "macro_f1": [], "coverage": []}
    for _ in range(samples):
        selected_groups = rng.choice(unique, size=len(unique), replace=True)
        selected = np.concatenate([indexes[group] for group in selected_groups])
        result = _metrics(y_true[selected], y_pred[selected], labels)
        series["accuracy"].append(result["accuracy_all_cases_abstain_is_error"])
        series["macro_f1"].append(result["macro_f1_all_cases"])
        series["coverage"].append(result["coverage"])
    return {
        key: {
            "lower_95": float(np.quantile(values, 0.025)),
            "upper_95": float(np.quantile(values, 0.975)),
        }
        for key, values in series.items()
    }



def _paired_group_bootstrap_deltas(
    y_true: np.ndarray,
    predictions_by_arm: dict[str, np.ndarray],
    groups: np.ndarray,
    labels: list[str],
    *,
    seed: int = 20261230,
    samples: int = 20000,
) -> dict[str, dict[str, float | int]]:
    """Paired cluster-bootstrap macro-F1 differences using repository groups.

    Every replicate samples the same repository groups for every comparator.
    Abstentions count as errors, matching _metrics. Groups, not findings, are
    the resampling unit.
    """
    if samples < 100:
        raise ValueError("paired group bootstrap requires at least 100 samples")
    if len(y_true) != len(groups) or any(len(pred) != len(y_true) for pred in predictions_by_arm.values()):
        raise ValueError("labels, groups and prediction arrays must have identical lengths")
    unique = np.unique(groups)
    if len(unique) < 2:
        raise ValueError("paired group bootstrap requires at least two repository groups")
    class_index = {label: index for index, label in enumerate(labels)}
    group_confusions: dict[str, list[np.ndarray]] = {arm: [] for arm in predictions_by_arm}
    group_indexes = [np.flatnonzero(groups == group) for group in unique]
    for indexes in group_indexes:
        for arm, predictions in predictions_by_arm.items():
            matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
            for actual, predicted in zip(y_true[indexes], predictions[indexes]):
                row = class_index[str(actual)]
                column = class_index.get(str(predicted))
                if column is not None:
                    matrix[row, column] += 1
            group_confusions[arm].append(matrix)

    def macro_f1(matrix: np.ndarray) -> float:
        true_positive = np.diag(matrix)
        support = matrix.sum(axis=1)
        predicted = matrix.sum(axis=0)
        denominator = support + predicted
        per_class = np.divide(
            2.0 * true_positive, denominator,
            out=np.zeros(len(labels), dtype=float), where=denominator > 0,
        )
        return float(per_class.mean())

    comparisons = {
        "icj_minus_tfidf": ("icj", "tfidf"),
        "icj_minus_text_only": ("icj", "text_only"),
        "text_only_minus_tfidf": ("text_only", "tfidf"),
    }
    if not set(sum((list(pair) for pair in comparisons.values()), [])) <= set(predictions_by_arm):
        raise ValueError("predictions_by_arm must include icj, text_only and tfidf")
    rng = np.random.default_rng(seed)
    values = {name: [] for name in comparisons}
    for _ in range(samples):
        selected = rng.integers(0, len(unique), size=len(unique))
        scores = {}
        for arm in ("icj", "text_only", "tfidf"):
            matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
            for index in selected:
                matrix += group_confusions[arm][int(index)]
            scores[arm] = macro_f1(matrix)
        for name, (left, right) in comparisons.items():
            values[name].append(scores[left] - scores[right])

    report = {}
    for name, distribution in values.items():
        array = np.asarray(distribution, dtype=float)
        report[name] = {
            "mean_delta": float(np.mean(array)),
            "lower_95": float(np.quantile(array, 0.025)),
            "upper_95": float(np.quantile(array, 0.975)),
            "probability_delta_gt_zero": float(np.mean(array > 0)),
            "valid_resamples": int(samples),
            "resampling_unit": "repository_group",
            "paired_same_resamples_across_arms": True,
            "seed": int(seed),
        }
    return report


def _parse_tag(text: str, prefix: str, labels: list[str]) -> str:
    match = re.search(rf"(?im)^\s*{re.escape(prefix)}\s*:\s*(.+?)\s*$", text)
    candidate = (match.group(1) if match else text).strip().strip('"').strip("'").rstrip(".").strip()
    if candidate.casefold() in {"abstain", "uncertain", "unknown"}:
        return "ABSTAIN"
    for label in labels:
        normalized = candidate.casefold()
        if normalized == label.casefold() or normalized.startswith(label.casefold() + " (") or normalized.startswith(label.casefold() + " -"):
            return label
    matches = [
        label for label in labels
        if re.search(rf"(?i)(?<![A-Za-z]){re.escape(label)}(?![A-Za-z])", text)
    ]
    return matches[0] if len(matches) == 1 else "ABSTAIN"


def _generate_raw(model, tokenizer, prompt: str) -> str:
    messages = [{"role": "user", "content": prompt}]
    inputs = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=True,
        return_dict=True, return_tensors="pt", truncation=True, max_length=1024,
    )
    input_length = inputs["input_ids"].shape[1]
    with torch.inference_mode():
        output = model.generate(
            **inputs, max_new_tokens=32, do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    return tokenizer.decode(output[0][input_length:], skip_special_tokens=True).strip()


def _generate(model, tokenizer, prompt: str, prefix: str, labels: list[str]) -> str:
    return _parse_tag(_generate_raw(model, tokenizer, prompt), prefix, labels)


def _prompt(text: str, labels: list[str], role: str) -> str:
    allowed = " | ".join(labels)
    prefix = "CHALLENGE" if role == "Challenger" else "FINAL_TAG" if role == "Judge" else "TAG"
    return (
        f"You are the {role} in a smart-contract security audit finding triage workflow.\n"
        "Assign exactly one primary vulnerability taxonomy tag using only the report text. "
        "Do not use severity, repository identity, or outside assumptions. "
        "If the evidence is insufficient, abstain.\n"
        f"Allowed tags: {allowed}\n"
        "Finding report:\n"
        f"{text}\n"
        f"Return exactly one line: {prefix}: <one allowed tag or ABSTAIN>. No explanation.\n"
    )



def _wilson_lower_bound(successes: int, trials: int, *, z: float = 1.96) -> float:
    """One-sided lower endpoint of the two-sided 95% Wilson interval."""
    if trials <= 0:
        return 0.0
    proportion = successes / trials
    denominator = 1.0 + (z * z / trials)
    center = proportion + (z * z / (2.0 * trials))
    radius = z * (
        (proportion * (1.0 - proportion) / trials)
        + (z * z / (4.0 * trials * trials))
    ) ** 0.5
    return max(0.0, (center - radius) / denominator)


def _calibrate_stability_gate(
    forward: list[str], reverse: list[str], truth: np.ndarray,
    *, min_stable: int = 10, target_wilson_lower: float = 0.70,
) -> dict[str, Any]:
    """Calibrate an order-stability abstention gate on a disjoint validation fold."""
    stable = [
        (left, actual)
        for left, right, actual in zip(forward, reverse, truth)
        if left != "ABSTAIN" and left == right
    ]
    correct = sum(prediction == actual for prediction, actual in stable)
    count = len(stable)
    precision = (correct / count) if count else None
    lower = _wilson_lower_bound(correct, count)
    enabled = count >= min_stable and lower >= target_wilson_lower
    return {
        "stable_validation_predictions": count,
        "correct_stable_validation_predictions": int(correct),
        "stable_selective_precision": precision,
        "wilson_95_lower_bound": lower,
        "minimum_stable_predictions": min_stable,
        "target_wilson_95_lower_bound": target_wilson_lower,
        "accept_stable_predictions": bool(enabled),
        "validation_rows": int(len(truth)),
    }


def _apply_stability_abstention(
    forward: str, reverse: str, *, gate_enabled: bool,
) -> str:
    """Only auto-emit a Judge tag when a validation-enabled order-stability gate passes."""
    if gate_enabled and forward != "ABSTAIN" and forward == reverse:
        return forward
    return "ABSTAIN"


def _judge_order_pair(
    model, tokenizer, text: str, labels: list[str],
    investigator: str, challenger: str,
) -> tuple[str, str, str, str]:
    """Run the same frozen Judge on alphabetical and reverse label orders."""
    suffix = (
        f"Investigator tag: {investigator}.\\n"
        f"Challenger tag: {challenger}.\\n"
        "Make the final decision; return exactly FINAL_TAG: <one allowed tag or ABSTAIN>."
    )
    forward_prompt = _prompt(text, labels, "Judge") + suffix
    reverse_labels = list(reversed(labels))
    reverse_prompt = _prompt(text, reverse_labels, "Judge") + suffix
    forward_raw = _generate_raw(model, tokenizer, forward_prompt)
    reverse_raw = _generate_raw(model, tokenizer, reverse_prompt)
    return (
        _parse_tag(forward_raw, "FINAL_TAG", labels),
        _parse_tag(reverse_raw, "FINAL_TAG", reverse_labels),
        forward_raw,
        reverse_raw,
    )


def run() -> dict[str, Any]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bastet-triage-") as temporary:
        frame, dataset_meta = load_annotated_rows(Path(temporary))
    labels = frame["label"].to_numpy(dtype=str)
    folds, split_seed = _group_oof_splits(frame, labels)
    target_tags = sorted(set(labels))
    groups = frame["repo_path"].to_numpy()
    n_rows = len(frame)

    # One out-of-fold prediction per row. No test fold contributes to the
    # vectorizer/classifier fitted for that fold; no test-driven model selection.
    tfidf_predictions = np.empty(n_rows, dtype=object)
    text_only_predictions = np.empty(n_rows, dtype=object)
    investigator_predictions = np.empty(n_rows, dtype=object)
    challenger_predictions = np.empty(n_rows, dtype=object)
    icj_predictions = np.empty(n_rows, dtype=object)
    icj_reverse_order_predictions = np.empty(n_rows, dtype=object)
    judge_raw_outputs = np.empty(n_rows, dtype=object)
    judge_reverse_raw_outputs = np.empty(n_rows, dtype=object)
    fold_ids = np.full(n_rows, -1, dtype=int)
    text_only_seconds = 0.0
    icj_seconds = 0.0
    fold_results: list[dict[str, Any]] = []

    torch.set_num_threads(2)
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, trust_remote_code=False,
    )
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, torch_dtype=torch.float32,
        use_safetensors=True, trust_remote_code=False,
    )
    model.eval()
    resolved_revision = getattr(model.config, "_commit_hash", None)
    smoke_text = (
        "A withdraw function allows any unprivileged caller to transfer all vault assets "
        "because the required owner authorization check is missing."
    )
    smoke_raw = _generate_raw(
        model, tokenizer, _prompt(smoke_text, list(TARGET_TAGS), "single-pass text-only analyst")
    )
    smoke_prediction = _parse_tag(smoke_raw, "TAG", list(TARGET_TAGS))
    print(f"BASTET_SYNTHETIC_FORMAT_SMOKE raw={smoke_raw!r} parsed={smoke_prediction!r}")

    raw_forward_predictions = np.empty(n_rows, dtype=object)
    stability_predictions = np.empty(n_rows, dtype=bool)
    calibration_details: list[dict[str, Any]] = []

    for fold_id, (_, test_idx) in enumerate(folds):
        # Each outer fold uses one separate repository fold for abstention
        # calibration and the remaining two folds for the TF-IDF fit.
        validation_fold_id = (fold_id + 1) % len(folds)
        validation_idx = folds[validation_fold_id][1]
        all_indexes = np.arange(n_rows)
        fit_idx = np.setdiff1d(
            all_indexes, np.concatenate([test_idx, validation_idx])
        )
        train_groups = set(groups[fit_idx])
        validation_groups = set(groups[validation_idx])
        test_groups = set(groups[test_idx])
        if train_groups & validation_groups or train_groups & test_groups or validation_groups & test_groups:
            raise AssertionError(f"repository leakage in Bastet fold {fold_id}")
        if set(labels[fit_idx]) != set(target_tags):
            raise RuntimeError(f"fit partition in fold {fold_id} lacks one or more classes")

        fit_text = frame.iloc[fit_idx]["text"].tolist()
        test_text = frame.iloc[test_idx]["text"].tolist()
        validation_text = frame.iloc[validation_idx]["text"].tolist()
        y_fit = labels[fit_idx]
        y_test_fold = labels[test_idx]
        y_validation = labels[validation_idx]

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2), min_df=2, max_features=50000,
            sublinear_tf=True, strip_accents="unicode",
        )
        fit_matrix = vectorizer.fit_transform(fit_text)
        test_matrix = vectorizer.transform(test_text)
        baseline = LinearSVC(class_weight="balanced", random_state=42)
        baseline.fit(fit_matrix, y_fit)
        fold_tfidf = baseline.predict(test_matrix)

        # The LLM is frozen and zero-shot. A separate repository fold is used
        # only to calibrate the order-stability abstention gate.
        validation_forward: list[str] = []
        validation_reverse: list[str] = []
        for local_index, row_index in enumerate(validation_idx):
            validation_start_time = time.perf_counter()
            validation_finding = validation_text[local_index]
            investigator = _generate(
                model, tokenizer,
                _prompt(validation_finding, target_tags, "Investigator"),
                "TAG", target_tags,
            )
            challenger_prompt = (
                _prompt(validation_finding, target_tags, "Challenger")
                + f"Investigator preliminary tag: {investigator}.\\n"
                + "Challenge or uphold the proposed tag; return CHALLENGE: <tag or ABSTAIN>."
            )
            challenger = _generate(
                model, tokenizer, challenger_prompt, "CHALLENGE", target_tags
            )
            forward, reverse, _, _ = _judge_order_pair(
                model, tokenizer, validation_finding, target_tags,
                investigator, challenger,
            )
            validation_forward.append(forward)
            validation_reverse.append(reverse)
            icj_seconds += time.perf_counter() - validation_start_time

        gate = _calibrate_stability_gate(
            validation_forward, validation_reverse, y_validation,
            min_stable=10, target_wilson_lower=0.70,
        )
        gate["validation_fold"] = int(validation_fold_id)
        gate["validation_repository_groups"] = int(len(validation_groups))
        gate["fit_repository_groups"] = int(len(train_groups))
        gate["test_repository_groups"] = int(len(test_groups))
        calibration_details.append({"test_fold": fold_id, **gate})

        for local_index, row_index in enumerate(test_idx):
            finding = test_text[local_index]
            tfidf_predictions[row_index] = str(fold_tfidf[local_index])
            fold_ids[row_index] = fold_id

            text_prompt = _prompt(finding, target_tags, "single-pass text-only analyst")
            start_time = time.perf_counter()
            text_only_predictions[row_index] = _generate(
                model, tokenizer, text_prompt, "TAG", target_tags
            )
            text_only_seconds += time.perf_counter() - start_time

            start_time = time.perf_counter()
            investigator = _generate(
                model, tokenizer, _prompt(finding, target_tags, "Investigator"),
                "TAG", target_tags,
            )
            challenger_prompt = (
                _prompt(finding, target_tags, "Challenger")
                + f"Investigator preliminary tag: {investigator}.\\n"
                + "Challenge or uphold the proposed tag; return CHALLENGE: <tag or ABSTAIN>."
            )
            challenger = _generate(
                model, tokenizer, challenger_prompt, "CHALLENGE", target_tags
            )
            forward, reverse, judge_raw, reverse_judge_raw = _judge_order_pair(
                model, tokenizer, finding, target_tags, investigator, challenger
            )
            icj_seconds += time.perf_counter() - start_time

            final_judge = _apply_stability_abstention(
                forward, reverse,
                gate_enabled=bool(gate["accept_stable_predictions"]),
            )
            investigator_predictions[row_index] = investigator
            challenger_predictions[row_index] = challenger
            raw_forward_predictions[row_index] = forward
            icj_predictions[row_index] = final_judge
            icj_reverse_order_predictions[row_index] = reverse
            stability_predictions[row_index] = bool(
                forward != "ABSTAIN" and forward == reverse
            )
            judge_raw_outputs[row_index] = judge_raw
            judge_reverse_raw_outputs[row_index] = reverse_judge_raw

        fold_results.append({
            "fold": fold_id,
            "fit_rows": int(len(fit_idx)),
            "validation_rows": int(len(validation_idx)),
            "test_rows": int(len(test_idx)),
            "fit_repo_groups": int(len(train_groups)),
            "validation_repo_groups": int(len(validation_groups)),
            "test_repo_groups": int(len(test_groups)),
            "fit_class_counts": dict(Counter(y_fit)),
            "validation_class_counts": dict(Counter(y_validation)),
            "test_class_counts": dict(Counter(y_test_fold)),
            "calibrated_stability_gate": gate,
            "tfidf_macro_f1": float(f1_score(
                y_test_fold, fold_tfidf, labels=target_tags, average="macro", zero_division=0
            )),
            "repo_group_disjoint": True,
        })

    prediction_arrays = (
        tfidf_predictions, text_only_predictions, investigator_predictions,
        challenger_predictions, icj_predictions, icj_reverse_order_predictions,
        raw_forward_predictions, stability_predictions, judge_raw_outputs, judge_reverse_raw_outputs,
    )
    if np.any(fold_ids < 0) or any(any(value is None for value in array) for array in prediction_arrays):
        raise AssertionError("Bastet OOF evaluation did not produce exactly one prediction for every row")

    baseline_result = _metrics(labels, tfidf_predictions, target_tags)
    text_only_result = _metrics(labels, text_only_predictions, target_tags)
    icj_result = _metrics(labels, icj_predictions, target_tags)
    paired_group_bootstrap = _paired_group_bootstrap_deltas(
        labels,
        {"tfidf": tfidf_predictions, "text_only": text_only_predictions, "icj": icj_predictions},
        groups,
        target_tags,
        seed=20261230,
        samples=20000,
    )
    icj_reverse_result = _metrics(labels, icj_reverse_order_predictions, target_tags)
    report = {
        "experiment_id": "bastet-expert-labelled-finding-triage-icj-v3-four-fold-oof-validation-calibrated-order-stability",
        "dataset": {
            **dataset_meta,
            "license": "CC BY-NC 4.0",
            "citation": "Bastet: Fine-Grained Expert-Labeled DeFi Vulnerability Findings, arXiv:2606.03387",
            "raw_text_saved_to_artifacts": False,
            "raw_contract_code_used": False,
        },
        "model": {
            "id": MODEL_ID,
            "requested_revision": MODEL_REVISION,
            "resolved_revision": resolved_revision,
            "license": "Apache-2.0",
            "device": "CPU",
            "shared_weights_across_roles": True,
            "judge_label_order_sensitivity": "alphabetical versus reverse alphabetical on identical finding text; final tag is emitted only when the two frozen Judge calls agree and a disjoint validation fold enables the Wilson-bound abstention gate",
            "synthetic_format_smoke_prediction": smoke_prediction,
            "generation": {"do_sample": False, "max_new_tokens": 32},
            "test_time_model_selection": "none; fixed checkpoint/prompts/decoding; per-outer-fold abstention gate calibrated only on a repository-disjoint validation fold",
        },
        "split": {
            "strategy": "four-fold StratifiedGroupKFold; each outer test fold is repository-disjoint from a separate validation fold used only for abstention calibration and a two-fold TF-IDF fit partition; every row is test once and validation once",
            "seed": split_seed,
            "rows_scored_once": int(n_rows),
            "repository_groups": int(pd.Series(groups).nunique()),
            "folds": fold_results,
            "repo_group_disjoint_per_fold": True,
            "no_test_fold_used_for_training_or_selection": True,
            "validation_fold_used_only_for_icj_abstention_calibration": True,
            "abstention_calibration": calibration_details,
        },
        "paired_group_bootstrap_95": paired_group_bootstrap,
        "comparators": {
            "tfidf_linear_svc": {
                "metrics": baseline_result,
                "group_bootstrap_95": _group_bootstrap(labels, tfidf_predictions, groups, target_tags),
                "confusion_matrix": _confusion_matrix(labels, tfidf_predictions, target_tags),
            },
            "local_llm_text_only": {
                "metrics": text_only_result,
                "group_bootstrap_95": _group_bootstrap(labels, text_only_predictions, groups, target_tags),
                "confusion_matrix": _confusion_matrix(labels, text_only_predictions, target_tags),
                "calls": int(n_rows),
                "inference_seconds": text_only_seconds,
            },
            "local_llm_investigate_challenge_judge": {
                "metrics": icj_result,
                "raw_forward_order_diagnostic": {
                    "metrics": _metrics(labels, raw_forward_predictions, target_tags),
                    "confusion_matrix": _confusion_matrix(labels, raw_forward_predictions, target_tags),
                },
                "stability_gate": {
                    "policy": "accept only if forward and reverse Judge outputs agree; enable auto-accept per fold only when validation stable predictions >= 10 and Wilson 95% lower precision bound >= 0.70; otherwise abstain on every test row in that fold",
                    "validation_calibration_by_fold": calibration_details,
                    "stable_test_rows": int(np.sum(stability_predictions)),
                    "auto_accepted_test_rows": int(np.sum(icj_predictions != "ABSTAIN")),
                    "human_review_test_rows": int(np.sum(icj_predictions == "ABSTAIN")),
                },
                "group_bootstrap_95": _group_bootstrap(labels, icj_predictions, groups, target_tags),
                "calls": int(8 * n_rows),
                "inference_seconds": icj_seconds,
                "investigator_abstentions": int(np.sum(investigator_predictions == "ABSTAIN")),
                "challenger_abstentions": int(np.sum(challenger_predictions == "ABSTAIN")),
                "confusion_matrix": _confusion_matrix(labels, icj_predictions, target_tags),
                "raw_judge_outputs": judge_raw_outputs.tolist(),
                "label_order_sensitivity": {
                    "alternative_label_order": list(reversed(target_tags)),
                    "metrics": icj_reverse_result,
                    "confusion_matrix": _confusion_matrix(labels, icj_reverse_order_predictions, target_tags),
                    "raw_judge_outputs": judge_reverse_outputs.tolist() if False else judge_reverse_raw_outputs.tolist(),
                    "interpretation": "predeclared prompt-order sensitivity diagnostic on identical findings; not used to select or tune a final model",
                },
            },
        },
        "predictions": {
            "fold_id": fold_ids.tolist(),
            "text_only": text_only_predictions.tolist(),
            "investigator": investigator_predictions.tolist(),
            "challenger": challenger_predictions.tolist(),
            "icj_judge": icj_predictions.tolist(),
            "icj_judge_raw_forward_order": raw_forward_predictions.tolist(),
            "icj_judge_order_stable": stability_predictions.tolist(),
            "icj_judge_reverse_label_order": icj_reverse_order_predictions.tolist(),
            "tfidf": tfidf_predictions.tolist(),
            "true_tags": labels.tolist(),
            "repo_group_sha256": [hashlib.sha256(value.encode()).hexdigest() for value in groups],
            "property_id_sha256": [
                hashlib.sha256(str(value).encode()).hexdigest()
                for value in frame["Property"].tolist()
            ],
        },
        "limitations": [
            "This is vulnerability-finding taxonomy classification, not end-to-end SOC incident triage.",
            "The downloaded public CSV contains fewer tag-labelled rows than the paper-reported 849; the observed count and discrepancy are recorded.",
            "The task uses single-tag rows only; multi-tag findings are excluded.",
            "The local LLM uses the same shared weights for Investigator, Challenger and Judge; roles are prompt-separated, not independently trained agents.",
            "The Bastet release is CC BY-NC 4.0; this experiment is non-commercial academic research only.",
            "The paper describes a two-annotator consensus protocol, but the downloaded CSV does not expose row-level reviewer identities/status values.",
            "The order-stability abstention gate is calibrated on one repository-disjoint validation fold per outer fold; it may intentionally abstain on all test findings if validation evidence is insufficient.",
            "Four-fold out-of-fold evaluation estimates performance on this selected corpus; it does not remedy the source annotation-count discrepancy or missing reviewer metadata.",
            "Judge label-order sensitivity is a predeclared diagnostic; no prompt variant is selected using held-out predictions.",
        ],
    }
    report_path = OUTPUT / "bastet-triage-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    predictions_path = OUTPUT / "bastet-triage-predictions.json"
    predictions_path.write_text(json.dumps(report["predictions"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report["report_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


if __name__ == "__main__":
    run()
