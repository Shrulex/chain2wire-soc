"""Repository-level graph extraction helpers."""
from __future__ import annotations

import hashlib
from pathlib import PurePosixPath

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.ir import CodeGraph, stable_graph_id
from services.graph_ml.package_hooks import (
    attach_setup_py_hooks,
    extract_npm_manifest_graph,
)


SUPPORTED_SUFFIXES = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".sol"}


def extract_file_graph(file_path: str, source_code: str) -> CodeGraph:
    normalized = str(PurePosixPath(file_path.replace("\\", "/")))
    name = PurePosixPath(normalized).name.lower()
    if name == "package.json":
        return extract_npm_manifest_graph(source_code, normalized)

    graph = extract_code_graph(source_code, normalized)
    if name == "setup.py":
        graph = attach_setup_py_hooks(graph, source_code)
    return graph


def merge_code_graphs(graphs: list[CodeGraph]) -> CodeGraph:
    """Merge per-file graphs while preserving stable file-scoped node IDs."""
    if not graphs:
        raise ValueError("at least one file graph is required")
    for graph in graphs:
        graph.validate()

    ordered = sorted(graphs, key=lambda item: item.file_path)
    digest = hashlib.sha256()
    for graph in ordered:
        digest.update(graph.graph_id.encode("ascii"))
        digest.update(b"\0")
    graph_id = "repo-cg-" + digest.hexdigest()[:24]
    source_digest = hashlib.sha256(
        "".join(item.source_sha256 for item in ordered).encode("ascii")
    ).hexdigest()

    merged = CodeGraph(
        graph_id=graph_id,
        file_path="repository://multi-file",
        language="mixed",
        source_sha256=source_digest,
        extractor_version="0.1.0",
        nodes=[node for graph in ordered for node in graph.nodes],
        edges=[edge for graph in ordered for edge in graph.edges],
        syntax_has_errors=any(graph.syntax_has_errors for graph in ordered),
        warnings=sorted({warning for graph in ordered for warning in graph.warnings}),
    )
    merged.validate()
    return merged


def extract_repository_graph(files: dict[str, str]) -> CodeGraph:
    if not files:
        raise ValueError("files must contain at least one source file")
    graphs: list[CodeGraph] = []
    for path, content in sorted(files.items()):
        suffix = PurePosixPath(path).suffix.lower()
        if PurePosixPath(path).name.lower() != "package.json" and suffix not in SUPPORTED_SUFFIXES:
            continue
        graphs.append(extract_file_graph(path, content))
    if not graphs:
        raise ValueError("no supported source files found")
    return merge_code_graphs(graphs)
