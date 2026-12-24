import pytest

pytest.importorskip("torch")
pytest.importorskip("transformers")
pytest.importorskip("gdown")
pytest.importorskip("pandas")
pytest.importorskip("sklearn")

from eval.run_bastet_triage import _clean_text, _metrics, _parse_tag, _prompt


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
