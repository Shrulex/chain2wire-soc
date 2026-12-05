"""Strict JSONL validation for QLoRA code-audit examples."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class AuditEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    reason: str = Field(min_length=1)


class CodeAuditOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hypothesis: str = Field(min_length=1)
    severity: Literal["critical", "high", "medium", "low", "info", "unknown"]
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[AuditEvidence] = Field(min_length=1)
    foundry_poc_template: str | None = None
    limitations: list[str] = Field(default_factory=list)


def load_qlora_jsonl(path: str | Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    groups: dict[str, set[str]] = {
        "train": set(), "validation": set(), "test": set()
    }

    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSON on QLoRA dataset line {line_number}: {exc.msg}"
                ) from exc
            if not isinstance(record, dict):
                raise ValueError(f"QLoRA dataset line {line_number} must be an object")

            for field_name in ("group_id", "split", "instruction", "input", "output"):
                if field_name not in record:
                    raise ValueError(
                        f"QLoRA dataset line {line_number} is missing {field_name}"
                    )
            group_id = str(record["group_id"]).strip()
            split = str(record["split"])
            if not group_id or split not in groups:
                raise ValueError(
                    f"QLoRA dataset line {line_number} has invalid group_id or split"
                )
            if not all(
                isinstance(record[field], str) and record[field].strip()
                for field in ("instruction", "input", "output")
            ):
                raise ValueError(
                    f"QLoRA dataset line {line_number}: instruction/input/output must be non-empty strings"
                )
            try:
                CodeAuditOutput.model_validate(json.loads(record["output"]))
            except (json.JSONDecodeError, ValidationError) as exc:
                raise ValueError(
                    f"QLoRA dataset line {line_number} output is not valid CodeAuditOutput JSON"
                ) from exc

            groups[split].add(group_id)
            records.append(record)

    for split in ("train", "validation", "test"):
        if not groups[split]:
            raise ValueError(f"QLoRA dataset requires a non-empty {split} split")
    split_names = list(groups)
    for index, left in enumerate(split_names):
        for right in split_names[index + 1:]:
            overlap = groups[left] & groups[right]
            if overlap:
                raise ValueError(
                    f"QLoRA group leakage between {left} and {right}: {sorted(overlap)[:5]}"
                )
    return records
