"""Typed heterogeneous code-graph intermediate representation.

This module is deliberately dependency-light: graph extraction and fixture
validation run without PyTorch or PyTorch Geometric.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import PurePosixPath
from typing import Any, Literal


NodeType = Literal["syntax", "symbol", "call", "hook"]


@dataclass(slots=True)
class GraphNode:
    node_id: str
    node_type: NodeType
    kind: str
    file_path: str
    line_start: int
    line_end: int
    text: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.node_id or not self.kind or not self.file_path:
            raise ValueError("node_id, kind, and file_path must be non-empty")
        if self.node_type not in {"syntax", "symbol", "call", "hook"}:
            raise ValueError(f"unsupported node_type: {self.node_type}")
        if self.line_start < 1 or self.line_end < self.line_start:
            raise ValueError("node source lines must be positive and ordered")


@dataclass(slots=True)
class GraphEdge:
    source: str
    target: str
    relation: str
    attributes: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.source or not self.target or not self.relation:
            raise ValueError("edge source, target, and relation must be non-empty")


@dataclass(slots=True)
class CodeGraph:
    graph_id: str
    file_path: str
    language: str
    source_sha256: str
    extractor_version: str
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[GraphEdge] = field(default_factory=list)
    syntax_has_errors: bool = False
    warnings: list[str] = field(default_factory=list)

    def validate(self) -> None:
        if not self.graph_id or not self.file_path or not self.language:
            raise ValueError("graph_id, file_path, and language must be non-empty")
        if len(self.source_sha256) != 64:
            raise ValueError("source_sha256 must be a 64-character SHA-256 hex digest")
        try:
            int(self.source_sha256, 16)
        except ValueError as exc:
            raise ValueError("source_sha256 must be hexadecimal") from exc

        ids: set[str] = set()
        for node in self.nodes:
            node.validate()
            if node.node_id in ids:
                raise ValueError(f"duplicate node_id: {node.node_id}")
            ids.add(node.node_id)

        for edge in self.edges:
            edge.validate()
            if edge.source not in ids or edge.target not in ids:
                raise ValueError(
                    f"edge references missing node: {edge.source!r} -> {edge.target!r}"
                )

    @property
    def nodes_by_id(self) -> dict[str, GraphNode]:
        return {node.node_id: node for node in self.nodes}

    def summary(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for node in self.nodes:
            counts[node.node_type] = counts.get(node.node_type, 0) + 1
        relation_counts: dict[str, int] = {}
        for edge in self.edges:
            relation_counts[edge.relation] = relation_counts.get(edge.relation, 0) + 1
        return {
            "graph_id": self.graph_id,
            "file_path": self.file_path,
            "language": self.language,
            "source_sha256": self.source_sha256,
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
            "node_type_counts": counts,
            "relation_counts": relation_counts,
            "syntax_has_errors": self.syntax_has_errors,
            "warnings": list(self.warnings),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "graph_id": self.graph_id,
            "file_path": self.file_path,
            "language": self.language,
            "source_sha256": self.source_sha256,
            "extractor_version": self.extractor_version,
            "nodes": [asdict(node) for node in self.nodes],
            "edges": [asdict(edge) for edge in self.edges],
            "syntax_has_errors": self.syntax_has_errors,
            "warnings": list(self.warnings),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "CodeGraph":
        graph = cls(
            graph_id=str(raw["graph_id"]),
            file_path=str(raw["file_path"]),
            language=str(raw["language"]),
            source_sha256=str(raw["source_sha256"]),
            extractor_version=str(raw.get("extractor_version", "unknown")),
            nodes=[GraphNode(**item) for item in raw.get("nodes", [])],
            edges=[GraphEdge(**item) for item in raw.get("edges", [])],
            syntax_has_errors=bool(raw.get("syntax_has_errors", False)),
            warnings=list(raw.get("warnings", [])),
        )
        graph.validate()
        return graph


def stable_graph_id(file_path: str, source: bytes, extractor_version: str) -> str:
    normalized_path = str(PurePosixPath(file_path.replace("\\", "/")))
    digest = hashlib.sha256()
    digest.update(normalized_path.encode("utf-8"))
    digest.update(b"\0")
    digest.update(source)
    digest.update(b"\0")
    digest.update(extractor_version.encode("utf-8"))
    return "cg-" + digest.hexdigest()[:24]
