"""Non-executing package install-hook extraction for npm and Python metadata."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode, stable_graph_id


EXTRACTOR_VERSION = "0.1.0"
NPM_LIFECYCLE_HOOKS = {
    "preinstall", "install", "postinstall", "prepare",
    "prepublish", "preprepare", "postprepare", "prepack", "postpack",
}


def extract_npm_manifest_graph(
    package_json_text: str,
    file_path: str = "package.json",
) -> CodeGraph:
    """Create graph evidence for lifecycle hooks without running their commands."""
    source = package_json_text.encode("utf-8")
    try:
        manifest = json.loads(package_json_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid package.json: {exc.msg} at line {exc.lineno}") from exc
    if not isinstance(manifest, dict):
        raise ValueError("package.json root must be a JSON object")

    scripts = manifest.get("scripts", {})
    if scripts is None:
        scripts = {}
    if not isinstance(scripts, dict):
        raise ValueError("package.json scripts must be a JSON object")

    graph_id = stable_graph_id(file_path, source, EXTRACTOR_VERSION)
    graph = CodeGraph(
        graph_id=graph_id,
        file_path=file_path,
        language="json",
        source_sha256=hashlib.sha256(source).hexdigest(),
        extractor_version=EXTRACTOR_VERSION,
    )

    source_lines = package_json_text.splitlines()
    for hook_name in sorted(NPM_LIFECYCLE_HOOKS):
        command = scripts.get(hook_name)
        if not isinstance(command, str):
            continue
        matching_line = next(
            (
                index
                for index, line in enumerate(source_lines, start=1)
                if re.search(r'"' + re.escape(hook_name) + r'"\s*:', line)
            ),
            1,
        )
        hook_id = f"{graph_id}-hook-{hook_name}"
        evidence_id = f"{graph_id}-script-{hook_name}"
        graph.nodes.extend(
            [
                GraphNode(
                    node_id=hook_id,
                    node_type="hook",
                    kind="npm_lifecycle",
                    file_path=file_path,
                    line_start=matching_line,
                    line_end=matching_line,
                    text=command,
                    attributes={
                        "hook_name": hook_name,
                        "package_name": manifest.get("name"),
                        "package_version": manifest.get("version"),
                        "execution": "not_executed",
                    },
                ),
                GraphNode(
                    node_id=evidence_id,
                    node_type="syntax",
                    kind="package_script",
                    file_path=file_path,
                    line_start=matching_line,
                    line_end=matching_line,
                    text=command,
                    attributes={"manifest_key": f"scripts.{hook_name}"},
                ),
            ]
        )
        graph.edges.append(
            GraphEdge(
                source=hook_id,
                target=evidence_id,
                relation="executes",
                attributes={"source": "package.json", "execution": "not_executed"},
            )
        )

    graph.validate()
    return graph


def attach_setup_py_hooks(graph: CodeGraph, source_code: str) -> CodeGraph:
    """Attach setup.py install/custom-command hook nodes to syntax evidence.

    This is a lexical/AST-node indicator pass; it does not import setup.py and
    never executes project code. Slither-style semantic resolution is not
    inferred from these simple indicators.
    """
    if graph.language != "python":
        raise ValueError("setup.py hook extraction requires a Python code graph")

    indicators = (
        ("custom_install", r"cmdclass"),
        ("custom_command", r"install\s*\("),
        ("custom_develop", r"develop\s*\("),
    )
    lines = source_code.splitlines()
    for hook_name, pattern in indicators:
        matches = [
            index for index, line in enumerate(lines, start=1)
            if re.search(pattern, line)
        ]
        if not matches:
            continue

        hook_line = matches[0]
        matching_nodes = [
            node for node in graph.nodes
            if node.node_type == "syntax"
            and node.line_start <= hook_line <= node.line_end
        ]
        candidate = (
            min(
                matching_nodes,
                key=lambda node: (
                    node.line_end - node.line_start,
                    -int(node.attributes.get("depth", 0)),
                ),
            )
            if matching_nodes else None
        )
        hook_id = f"{graph.graph_id}-setup-hook-{hook_name}"
        if hook_id in graph.nodes_by_id:
            continue
        graph.nodes.append(
            GraphNode(
                node_id=hook_id,
                node_type="hook",
                kind="python_setup_hook",
                file_path=graph.file_path,
                line_start=hook_line,
                line_end=hook_line,
                text=lines[hook_line - 1].strip()[:300],
                attributes={
                    "hook_name": hook_name,
                    "execution": "not_executed",
                    "detection": "lexical_indicator",
                },
            )
        )
        if candidate:
            graph.edges.append(
                GraphEdge(
                    source=hook_id,
                    target=candidate.node_id,
                    relation="declares",
                    attributes={"evidence_line": hook_line},
                )
            )

    graph.validate()
    return graph
