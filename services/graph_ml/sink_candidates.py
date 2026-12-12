"""Conservative source-code sink candidates (not vulnerability verdicts)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from services.graph_ml.ir import CodeGraph


@dataclass(frozen=True, slots=True)
class SinkCandidate:
    rule_id: str
    sink_symbol: str
    category: str
    node_id: str
    file_path: str
    line_start: int
    evidence: str


RULES = (
    ("JS-EXEC-001", "child_process.exec", "process_execution",
     re.compile(r"\bchild_process\.(?:exec|execSync|spawn|spawnSync)\b")),
    ("JS-DYN-001", "eval", "dynamic_code",
     re.compile(r"\b(?:eval|Function)\s*\(")),
    ("PY-EXEC-001", "subprocess", "process_execution",
     re.compile(r"\bsubprocess\.(?:run|Popen|call|check_output)\b")),
    ("PY-EXEC-002", "os.system", "process_execution",
     re.compile(r"\bos\.system\s*\(")),
    ("PY-DYN-001", "exec/eval", "dynamic_code",
     re.compile(r"\b(?:exec|eval|compile)\s*\(")),
    ("SOL-CALL-001", "delegatecall", "external_call",
     re.compile(r"\.delegatecall\s*\(")),
    ("SOL-CALL-002", "address.call", "external_call",
     re.compile(r"\.call(?:\s*\{[^}]*\})?\s*\(")),
    ("SOL-DESTROY-001", "selfdestruct", "destructive_operation",
     re.compile(r"\bselfdestruct\s*\(")),
)


def find_sink_candidates(graph: CodeGraph) -> list[SinkCandidate]:
    candidates: list[SinkCandidate] = []
    for node in graph.nodes:
        if node.node_type == "hook" and node.kind == "npm_lifecycle":
            hook_name = node.attributes.get("hook_name")
            if isinstance(hook_name, str) and hook_name:
                candidates.append(
                    SinkCandidate(
                        rule_id="NPM-HOOK-001",
                        sink_symbol=f"npm.script.{hook_name}",
                        category="lifecycle_execution",
                        node_id=node.node_id,
                        file_path=node.file_path,
                        line_start=node.line_start,
                        evidence=node.text[:240],
                    )
                )
            continue
        if node.node_type != "call":
            continue
        for rule_id, sink, category, pattern in RULES:
            if pattern.search(node.text):
                candidates.append(
                    SinkCandidate(
                        rule_id=rule_id,
                        sink_symbol=sink,
                        category=category,
                        node_id=node.node_id,
                        file_path=node.file_path,
                        line_start=node.line_start,
                        evidence=node.text[:240],
                    )
                )
    unique = {
        (item.rule_id, item.node_id): item
        for item in candidates
    }
    return sorted(unique.values(), key=lambda item: (item.line_start, item.rule_id))
