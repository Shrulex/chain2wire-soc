import pytest

pytest.importorskip("torch")
pytest.importorskip("transformers")
pytest.importorskip("gdown")
pytest.importorskip("pandas")
pytest.importorskip("sklearn")

from eval.run_bastet_triage import _clean_text, _confusion_matrix, _group_oof_splits, _group_split, _metrics, _parse_tag, _prompt


def test_bastet_tag_parser_accepts_only_exact_allowed_labels():
    labels = ["Access Control", "DoS", "Input Validation"]
    assert _parse_tag("TAG: Access Control", "TAG", labels) == "Access Control"
    assert _parse_tag("FINAL_TAG: ABSTAIN", "FINAL_TAG", labels) == "ABSTAIN"
    assert _parse_tag("FINAL_TAG: Access Control and DoS", "FINAL_TAG", labels) == "ABSTAIN"


def test_bastet_triage_prompt_uses_role_specific_output_prefix():
    labels = ["Access Control", "DoS"]
    assert "TAG: <one allowed tag or ABSTAIN>" in _prompt("finding", labels, "Investigator")
    assert "CHALLENGE: <one allowed tag or ABSTAIN>" in _prompt("finding", labels, "Challenger")
    assert "FINAL_TAG: <one allowed tag or ABSTAIN>" in _prompt("finding", labels, "Judge")


def test_bastet_text_cleaner_removes_explicit_severity_metadata():
    text = _clean_text("Description", "Severity: High\nA vulnerable access check allows unauthorized withdrawal.")
    assert "Severity: High" not in text
    assert "unauthorized withdrawal" in text


def test_bastet_metrics_count_abstentions_as_human_review_and_errors():
    result = _metrics(
        __import__("numpy").array(["DoS", "Access Control", "DoS"]),
        __import__("numpy").array(["DoS", "ABSTAIN", "Access Control"]),
        ["Access Control", "DoS"],
    )
    assert result["human_review_rate"] == 1 / 3
    assert result["coverage"] == 2 / 3
    assert result["accuracy_all_cases_abstain_is_error"] == 1 / 3



def test_bastet_confusion_matrix_exposes_class_collapse_and_abstentions():
    np = __import__("numpy")
    result = _confusion_matrix(
        np.asarray(["DoS", "Access Control", "Arithmetic", "DoS"]),
        np.asarray(["Access Control", "Access Control", "ABSTAIN", "Access Control"]),
        ["Access Control", "Arithmetic", "DoS"],
    )
    assert result["labels_true_rows_predicted_columns"] == [
        "Access Control", "Arithmetic", "DoS", "ABSTAIN"
    ]
    assert result["prediction_distribution"] == {
        "Access Control": 3, "Arithmetic": 0, "DoS": 0, "ABSTAIN": 1
    }
    assert result["counts"][1] == [0, 0, 0, 1]
    assert result["counts"][2] == [2, 0, 0, 0]


def test_bastet_four_fold_split_is_repo_disjoint_and_has_larger_test_partition():
    import pandas as pd
    labels = [label for label in ["DoS", "Input Validation", "Access Control",
                                  "Arithmetic", "Logic error", "Accounting Error"] for _ in range(12)]
    frame = pd.DataFrame({
        "repo_path": [f"repo-{index}" for index in range(len(labels))],
    })
    train, validation, test, seed = _group_split(frame, __import__("numpy").asarray(labels))
    assert len(test) >= 16
    assert len(validation) >= 16
    groups = frame["repo_path"].to_numpy()
    assert not (set(groups[train]) & set(groups[validation]))
    assert not (set(groups[train]) & set(groups[test]))
    assert not (set(groups[validation]) & set(groups[test]))
    assert set(labels[index] for index in train) == set(labels)
    assert set(labels[index] for index in validation) == set(labels)
    assert set(labels[index] for index in test) == set(labels)



def test_bastet_oof_split_scores_every_row_once_without_repository_leakage():
    import numpy as np
    import pandas as pd

    labels = np.asarray([
        label
        for label in ["DoS", "Input Validation", "Access Control",
                      "Arithmetic", "Logic error", "Accounting Error"]
        for _ in range(20)
    ])
    frame = pd.DataFrame({
        "repo_path": [f"repo-{index}" for index in range(len(labels))],
    })
    folds, seed = _group_oof_splits(frame, labels)
    tested = np.concatenate([test for _, test in folds])
    assert len(folds) == 4
    assert len(tested) == len(labels)
    assert sorted(tested.tolist()) == list(range(len(labels)))
    for train, test in folds:
        assert not (set(frame.iloc[train]["repo_path"]) & set(frame.iloc[test]["repo_path"]))
        assert set(labels[train]) == set(labels)
