"""Tree-sitter based AST/CFG/approximate DFG extraction for JS, TS, Python, Solidity."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode, stable_graph_id


EXTRACTOR_VERSION = "0.1.0"
MAX_SOURCE_BYTES = 1_000_000
MAX_GRAPH_NODES = 30_000

LANGUAGE_BY_EXTENSION = {
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "typescript", ".tsx": "tsx",
    ".py": "python", ".sol": "solidity",
}
LANGUAGE_ALIASES = {
    "js": "javascript", "javascript": "javascript", "jsx": "javascript",
    "ts": "typescript", "typescript": "typescript", "tsx": "tsx",
    "py": "python", "python": "python", "sol": "solidity", "solidity": "solidity",
}
CALL_NODE_TYPES = {
    "call", "call_expression", "function_call", "method_invocation",
    "new_expression", "constructor_invocation", "function_call_expression",
}
IDENTIFIER_TYPES = {
    "identifier", "type_identifier", "field_identifier",
    "property_identifier", "user_defined_type_name",
}
DEFINITION_PARENT_TYPES = {
    "variable_declarator", "assignment", "assignment_expression",
    "augmented_assignment", "short_var_declaration", "function_definition",
    "function_declaration", "class_definition", "class_declaration",
    "type_alias_declaration", "constant_declaration",
}
PARAMETER_PARENT_TYPES = {
    "parameters", "formal_parameters", "parameter", "typed_parameter",
    "default_parameter", "optional_parameter", "required_parameter",
}
BLOCK_NODE_TYPES = {
    "program", "module", "source_file", "translation_unit", "block",
    "statement_block", "suite", "class_body", "contract_body",
}
STATEMENT_SUFFIXES = ("_statement", "_declaration", "_definition")
STATEMENT_TYPES = {
    "function_definition", "function_declaration", "class_definition",
    "class_declaration", "variable_declaration", "lexical_declaration",
    "import_statement", "return_statement", "if_statement", "for_statement",
    "while_statement", "expression_statement",
}


@dataclass(slots=True)
class _NodeRecord:
    tree_node: Any
    node_id: str
    parent_type: str | None
    child_index: int
    first_named_child_type: str | None
    depth: int


def normalize_language(file_path: str, language: str | None = None) -> str:
    if language:
        key = LANGUAGE_ALIASES.get(language.lower().strip())
        if key:
            return key
        raise ValueError(f"unsupported source language: {language}")
    suffix = "." + file_path.rsplit(".", 1)[-1].lower() if "." in file_path else ""
    try:
        return LANGUAGE_BY_EXTENSION[suffix]
    except KeyError as exc:
        raise ValueError(f"unsupported source file extension: {suffix or '(none)'}") from exc


def _point_row(point: Any) -> int:
    row = getattr(point, "row", None)
    return int(row if row is not None else point[0])


def _is_call_node(node_type: str) -> bool:
    return node_type in CALL_NODE_TYPES or node_type.endswith("_call_expression")


def _is_statement_node(node_type: str) -> bool:
    return node_type in STATEMENT_TYPES or node_type.endswith(STATEMENT_SUFFIXES)


def _identifier_role(record: _NodeRecord, node_type: str) -> str:
    parent_type = record.parent_type or ""
    if node_type == "property_identifier":
        return "property"
    if parent_type in PARAMETER_PARENT_TYPES:
        return "definition"
    if parent_type in DEFINITION_PARENT_TYPES and record.child_index == 0:
        return "definition"
    if parent_type in {"label", "labeled_statement"}:
        return "label"
    return "read"


def _node_text(source: bytes, start: int, end: int, limit: int = 300) -> str:
    return source[start:min(end, start + limit)].decode("utf-8", errors="replace").strip()


def extract_code_graph(
    source_code: str,
    file_path: str,
    language: str | None = None,
    *,
    max_source_bytes: int = MAX_SOURCE_BYTES,
    max_nodes: int = MAX_GRAPH_NODES,
) -> CodeGraph:
    """Parse source into syntax, symbol, call and hook-ready typed graph nodes.

    AST edges preserve parser structure. CFG edges are sequential sibling
    statements within blocks. DFG edges are a conservative last-definition
    approximation, not lexical-scope or interprocedural SSA.
    """
    lang = normalize_language(file_path, language)
    source = source_code.encode("utf-8")
    if len(source) > max_source_bytes:
        raise ValueError(f"source file is {len(source)} bytes; limit is {max_source_bytes}")

    try:
        from tree_sitter import Parser
        from tree_sitter_language_pack import get_language
    except ImportError as exc:
        raise RuntimeError(
            "Tree-sitter is optional; install the graph extra with pip install -e .[graph]"
        ) from exc

    try:
        # tree-sitter-language-pack 1.9+ ships a native Parser/Node API whose
        # accessors intentionally differ from py-tree-sitter. This extractor
        # uses the upstream Node API (.type, .named_children, .start_point,
        # .root_node), so build the upstream parser from the pack's language
        # handle rather than mixing the two binding families.
        parser = Parser(get_language(lang))
    except Exception as exc:
        raise RuntimeError(f"could not initialize Tree-sitter grammar {lang!r}") from exc

    tree = parser.parse(source)
    root = tree.root_node
    graph_id = stable_graph_id(file_path, source, EXTRACTOR_VERSION)
    digest = hashlib.sha256(source).hexdigest()
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    records: list[_NodeRecord] = []
    syntax_ids_by_tree_id: dict[int, str] = {}
    symbol_ids_by_tree_id: dict[int, str] = {}
    last_definition: dict[str, str] = {}
    counter = 0

    def add_node(
        node_type: str, kind: str, start_row: int, end_row: int,
        text: str, attributes: dict[str, Any] | None = None,
    ) -> str:
        nonlocal counter
        if counter >= max_nodes:
            raise ValueError(f"code graph exceeds max_nodes={max_nodes}")
        node_id = f"{graph_id}-n{counter:06d}"
        counter += 1
        nodes.append(GraphNode(
            node_id=node_id,
            node_type=node_type,  # type: ignore[arg-type]
            kind=kind,
            file_path=file_path,
            line_start=max(1, start_row + 1),
            line_end=max(start_row + 1, end_row + 1),
            text=text[:300],
            attributes=attributes or {},
        ))
        return node_id

    def visit(
        tree_node: Any, parent_id: str | None = None,
        parent_type: str | None = None, child_index: int = 0,
        first_named_child_type: str | None = None, depth: int = 0,
    ) -> None:
        if not tree_node.is_named:
            return
        if len(nodes) >= max_nodes:
            raise ValueError(f"syntax graph exceeds max_nodes={max_nodes}")
        start_row = _point_row(tree_node.start_point)
        end_row = _point_row(tree_node.end_point)
        node_id = add_node(
            "syntax", str(tree_node.type), start_row, end_row,
            _node_text(source, tree_node.start_byte, tree_node.end_byte),
            {
                "depth": depth,
                "has_error": bool(tree_node.has_error),
                "is_missing": bool(tree_node.is_missing),
                "named_child_count": len(tree_node.named_children),
            },
        )
        syntax_ids_by_tree_id[int(tree_node.id)] = node_id
        records.append(_NodeRecord(
            tree_node=tree_node, node_id=node_id,
            parent_type=parent_type, child_index=child_index,
            first_named_child_type=first_named_child_type, depth=depth,
        ))
        if parent_id is not None:
            edges.append(GraphEdge(parent_id, node_id, "contains", {"ast": True}))

        named_children = list(tree_node.named_children)
        first_type = str(named_children[0].type) if named_children else None
        for index, child in enumerate(named_children):
            visit(child, node_id, str(tree_node.type), index, first_type, depth + 1)

    visit(root)

    # Build symbol occurrences and an explicitly approximate within-file def-use graph.
    for record in records:
        tree_node = record.tree_node
        node_type = str(tree_node.type)
        if node_type not in IDENTIFIER_TYPES:
            continue
        name = _node_text(source, tree_node.start_byte, tree_node.end_byte, 128)
        if not name:
            continue
        role = _identifier_role(record, node_type)
        symbol_id = add_node(
            "symbol", role, _point_row(tree_node.start_point),
            _point_row(tree_node.end_point), name,
            {"name": name, "role": role, "grammar_node_type": node_type},
        )
        symbol_ids_by_tree_id[int(tree_node.id)] = symbol_id
        if role not in {"property", "label"}:
            relation = "defines" if role == "definition" else "reads"
            edges.append(GraphEdge(record.node_id, symbol_id, relation, {"symbol": name}))
        if role == "definition":
            last_definition[name] = record.node_id
        elif role == "read" and name in last_definition:
            edges.append(GraphEdge(
                last_definition[name], record.node_id, "data_dep",
                {
                    "symbol": name,
                    "approximation": "last-definition-per-name; no lexical scope resolution",
                },
            ))

    # Explicit call nodes allow the scoring stage to focus on executable sinks.
    for record in records:
        tree_node = record.tree_node
        node_type = str(tree_node.type)
        if not _is_call_node(node_type):
            continue
        call_id = add_node(
            "call", node_type, _point_row(tree_node.start_point),
            _point_row(tree_node.end_point),
            _node_text(source, tree_node.start_byte, tree_node.end_byte),
            {"grammar_node_type": node_type},
        )
        edges.append(GraphEdge(record.node_id, call_id, "contains_call"))
        target_identifier = None
        for child in tree_node.named_children:
            queue = [child]
            while queue:
                candidate = queue.pop(0)
                if str(candidate.type) in IDENTIFIER_TYPES:
                    target_identifier = candidate
                    break
                queue[0:0] = list(candidate.named_children)
            if target_identifier is not None:
                break
        if target_identifier is not None:
            target_id = symbol_ids_by_tree_id.get(int(target_identifier.id))
            if target_id:
                edges.append(GraphEdge(call_id, target_id, "targets"))

    # Sequential statement edges, not branch-sensitive CFG reconstruction.
    for record in records:
        tree_node = record.tree_node
        if str(tree_node.type) not in BLOCK_NODE_TYPES:
            continue
        statements = [
            syntax_ids_by_tree_id[int(child.id)]
            for child in tree_node.named_children
            if int(child.id) in syntax_ids_by_tree_id
            and _is_statement_node(str(child.type))
        ]
        for left, right in zip(statements, statements[1:]):
            edges.append(GraphEdge(
                left, right, "cfg_next",
                {"approximation": "sequential siblings in block"},
            ))

    graph = CodeGraph(
        graph_id=graph_id,
        file_path=file_path,
        language=lang,
        source_sha256=digest,
        extractor_version=EXTRACTOR_VERSION,
        nodes=nodes,
        edges=edges,
        syntax_has_errors=bool(root.has_error),
        warnings=[
            "DFG edges are intrafile last-definition-per-name approximations; lexical scopes and interprocedural flow are not resolved.",
            "CFG edges cover sequential sibling statements only; branch, exception, and loop back-edges are not reconstructed.",
        ],
    )
    graph.validate()
    return graph
