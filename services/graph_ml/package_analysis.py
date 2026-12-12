"""Bounded, non-executing multi-file npm source analysis."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import json
from pathlib import PurePosixPath

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.ir import CodeGraph
from services.graph_ml.package_hooks import extract_npm_manifest_graph
from services.graph_ml.sink_candidates import SinkCandidate, find_sink_candidates


@dataclass(frozen=True, slots=True)
class AnalyzedPackageFile:
    graph: CodeGraph
    candidates: list[SinkCandidate]


def analyze_npm_package_sources(
    files: Sequence[tuple[str, str]],
) -> list[AnalyzedPackageFile]:
    """Parse package.json and JavaScript/TypeScript files; never import or execute them."""
    if not files:
        raise ValueError("at least one package source file is required")
    if len(files) > 50:
        raise ValueError("package analysis accepts at most 50 source files")

    manifests = [(path, source) for path, source in files if PurePosixPath(path).name == "package.json"]
    if len(manifests) != 1 or manifests[0][0] != "package.json":
        raise ValueError("exactly one root package.json is required")
    try:
        manifest = json.loads(manifests[0][1])
    except json.JSONDecodeError as exc:
        raise ValueError("package.json must contain valid JSON") from exc
    if not isinstance(manifest, dict):
        raise ValueError("package.json root must be an object")

    seen: set[str] = set()
    total_bytes = 0
    results: list[AnalyzedPackageFile] = []
    for file_path, source_code in files:
        path = PurePosixPath(file_path)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise ValueError("package analysis requires normalized relative source paths")
        folded = file_path.casefold()
        if folded in seen:
            raise ValueError("package source file paths must be unique")
        seen.add(folded)
        source_bytes = source_code.encode("utf-8")
        total_bytes += len(source_bytes)
        if total_bytes > 4 * 1024 * 1024:
            raise ValueError("package source files exceed the 4 MiB aggregate limit")
        if len(source_bytes) > 1_000_000:
            raise ValueError(f"package source file exceeds 1,000,000 bytes: {file_path}")

        if path.name == "package.json":
            graph = extract_npm_manifest_graph(source_code, file_path)
        else:
            if path.suffix.lower() not in {".js", ".jsx", ".cjs", ".mjs", ".ts", ".tsx"}:
                raise ValueError(f"unsupported npm package source file: {file_path}")
            graph = extract_code_graph(source_code, file_path)
        graph.validate()
        results.append(
            AnalyzedPackageFile(
                graph=graph,
                candidates=find_sink_candidates(graph),
            )
        )

    return results
