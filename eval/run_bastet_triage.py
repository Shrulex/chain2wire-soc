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

    for fold_id, (train_idx, test_idx) in enumerate(folds):
        train_text = frame.iloc[train_idx]["text"].tolist()
        test_text = frame.iloc[test_idx]["text"].tolist()
        y_train = labels[train_idx]
        y_test_fold = labels[test_idx]
        test_groups = groups[test_idx]
        if set(groups[train_idx]) & set(test_groups):
            raise AssertionError(f"repository leakage in Bastet fold {fold_id}")

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2), min_df=2, max_features=50000,
            sublinear_tf=True, strip_accents="unicode",
        )
        train_matrix = vectorizer.fit_transform(train_text)
        test_matrix = vectorizer.transform(test_text)
        baseline = LinearSVC(class_weight="balanced", random_state=42)
        baseline.fit(train_matrix, y_train)
        fold_tfidf = baseline.predict(test_matrix)

        for local_index, row_index in enumerate(test_idx):
            text = test_text[local_index]
            tfidf_predictions[row_index] = str(fold_tfidf[local_index])
            fold_ids[row_index] = fold_id

            text_prompt = _prompt(text, target_tags, "single-pass text-only analyst")
            start_time = time.perf_counter()
            text_only_predictions[row_index] = _generate(
                model, tokenizer, text_prompt, "TAG", target_tags
            )
            text_only_seconds += time.perf_counter() - start_time

            start_time = time.perf_counter()
            investigator = _generate(
                model, tokenizer, _prompt(text, target_tags, "Investigator"), "TAG", target_tags
            )
            challenger_prompt = (
                _prompt(text, target_tags, "Challenger")
                + f"Investigator preliminary tag: {investigator}.\n"
                + "Challenge or uphold the proposed tag; return CHALLENGE: <tag or ABSTAIN>."
            )
            challenger = _generate(model, tokenizer, challenger_prompt, "CHALLENGE", target_tags)
            judge_prompt = (
                _prompt(text, target_tags, "Judge")
                + f"Investigator tag: {investigator}.\n"
                + f"Challenger tag: {challenger}.\n"
                + "Make the final decision; return exactly FINAL_TAG: <one allowed tag or ABSTAIN>."
            )
            judge_raw = _generate_raw(model, tokenizer, judge_prompt)
            judge = _parse_tag(judge_raw, "FINAL_TAG", target_tags)
            reverse_tags = list(reversed(target_tags))
            reverse_judge_prompt = (
                _prompt(text, reverse_tags, "Judge")
                + f"Investigator tag: {investigator}.\n"
                + f"Challenger tag: {challenger}.\n"
                + "Make the final decision; return exactly FINAL_TAG: <one allowed tag or ABSTAIN>."
            )
            reverse_judge_raw = _generate_raw(model, tokenizer, reverse_judge_prompt)
            reverse_judge = _parse_tag(reverse_judge_raw, "FINAL_TAG", reverse_tags)
            icj_seconds += time.perf_counter() - start_time

            investigator_predictions[row_index] = investigator
            challenger_predictions[row_index] = challenger
            icj_predictions[row_index] = judge
            icj_reverse_order_predictions[row_index] = reverse_judge
            judge_raw_outputs[row_index] = judge_raw
            judge_reverse_raw_outputs[row_index] = reverse_judge_raw

        fold_results.append({
            "fold": fold_id,
            "train_rows": int(len(train_idx)),
            "test_rows": int(len(test_idx)),
            "train_repo_groups": int(pd.Series(groups[train_idx]).nunique()),
            "test_repo_groups": int(pd.Series(test_groups).nunique()),
            "train_class_counts": dict(Counter(y_train)),
            "test_class_counts": dict(Counter(y_test_fold)),
            "tfidf_macro_f1": float(f1_score(
                y_test_fold, fold_tfidf, labels=target_tags, average="macro", zero_division=0
            )),
            "repo_group_disjoint": True,
        })

    prediction_arrays = (
        tfidf_predictions, text_only_predictions, investigator_predictions,
        challenger_predictions, icj_predictions, icj_reverse_order_predictions,
        judge_raw_outputs, judge_reverse_raw_outputs,
    )
    if np.any(fold_ids < 0) or any(any(value is None for value in array) for array in prediction_arrays):
        raise AssertionError("Bastet OOF evaluation did not produce exactly one prediction for every row")

    baseline_result = _metrics(labels, tfidf_predictions, target_tags)
    text_only_result = _metrics(labels, text_only_predictions, target_tags)
    icj_result = _metrics(labels, icj_predictions, target_tags)
    icj_reverse_result = _metrics(labels, icj_reverse_order_predictions, target_tags)
    report = {
        "experiment_id": "bastet-expert-labelled-finding-triage-icj-v2-four-fold-oof",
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
            "judge_label_order_sensitivity": "alphabetical versus reverse alphabetical; same finding text and same model checkpoint; diagnostic only",
            "synthetic_format_smoke_prediction": smoke_prediction,
            "generation": {"do_sample": False, "max_new_tokens": 32},
            "test_time_model_selection": "none; fixed checkpoint, prompts, decoding and TF-IDF hyperparameters",
        },
        "split": {
            "strategy": "four-fold StratifiedGroupKFold out-of-fold evaluation; every selected row is test exactly once; other three folds train each comparator",
            "seed": split_seed,
            "rows_scored_once": int(n_rows),
            "repository_groups": int(pd.Series(groups).nunique()),
            "folds": fold_results,
            "repo_group_disjoint_per_fold": True,
            "no_test_fold_used_for_training_or_selection": True,
        },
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
                "group_bootstrap_95": _group_bootstrap(labels, icj_predictions, groups, target_tags),
                "calls": int(4 * n_rows),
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
