import json

import pytest

from services.graph_ml.qlora_dataset import (
    CodeAuditOutput,
    load_qlora_jsonl,
)


def audit_output():
    return {
        "hypothesis": "Potential command execution from a package install hook.",
        "severity": "high",
        "confidence": 0.7,
        "evidence": [
            {
                "file_path": "setup.py",
                "line_start": 12,
                "line_end": 12,
                "reason": "Custom install hook invokes a process API.",
            }
        ],
        "foundry_poc_template": None,
        "limitations": ["Static evidence only; runtime behavior is unverified."],
    }


def test_audit_output_schema_requires_evidence_and_bounded_confidence():
    parsed = CodeAuditOutput.model_validate(audit_output())
    assert parsed.severity == "high"

    invalid = audit_output()
    invalid["confidence"] = 1.5
    with pytest.raises(ValueError):
        CodeAuditOutput.model_validate(invalid)


def test_qlora_dataset_validates_json_and_group_splits(tmp_path):
    records = [
        {
            "group_id": "package-a",
            "split": "train",
            "instruction": "Review this code.",
            "input": "subprocess.run(command)",
            "output": json.dumps(audit_output()),
        },
        {
            "group_id": "package-b",
            "split": "validation",
            "instruction": "Review this code.",
            "input": "safe_function()",
            "output": json.dumps(audit_output()),
        },
        {
            "group_id": "package-c",
            "split": "test",
            "instruction": "Review this code.",
            "input": "read_only()",
            "output": json.dumps(audit_output()),
        },
    ]
    path = tmp_path / "audit.jsonl"
    path.write_text("\n".join(json.dumps(item) for item in records), encoding="utf-8")

    loaded = load_qlora_jsonl(path)
    assert len(loaded) == 3


def test_qlora_dataset_rejects_repository_group_leakage(tmp_path):
    record = {
        "group_id": "same-package",
        "split": "train",
        "instruction": "Review this code.",
        "input": "source()",
        "output": json.dumps(audit_output()),
    }
    other = dict(record, split="validation")
    test = dict(record, group_id="test-package", split="test")
    path = tmp_path / "leak.jsonl"
    path.write_text(
        "\n".join(json.dumps(item) for item in (record, other, test)),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="group leakage"):
        load_qlora_jsonl(path)
