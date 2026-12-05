"""Optional Slither SSA IR bridge.

Slither is invoked through its Python API only when explicitly requested. The
bridge converts read/write operands into typed graph edges; it does not execute
contracts or claim that every detector finding has a precise taint path.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from services.graph_ml.ir import CodeGraph, GraphEdge, GraphNode


@dataclass(frozen=True, slots=True)
class SlitherIRRecord:
    line: int
    function: str
    instruction: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]


def attach_slither_ir_records(
    graph: CodeGraph,
    records: Iterable[SlitherIRRecord],
) -> CodeGraph:
    """Attach normalized SSA read/write records to their source syntax nodes."""
    syntax_nodes = [node for node in graph.nodes if node.node_type == "syntax"]
    next_index = 0

    for record in records:
        matching_nodes = [
            node for node in syntax_nodes
            if node.line_start <= record.line <= node.line_end
        ]
        source_node = (
            min(
                matching_nodes,
                key=lambda node: (
                    node.line_end - node.line_start,
                    -int(node.attributes.get("depth", 0)),
                ),
            )
            if matching_nodes else None
        )
        if source_node is None:
            graph.warnings.append(
                f"Slither IR at line {record.line} has no matching Tree-sitter syntax span."
            )
            continue

        def add_operand(name: str, role: str) -> str:
            nonlocal next_index
            node_id = f"{graph.graph_id}-slither-{next_index:06d}"
            next_index += 1
            graph.nodes.append(
                GraphNode(
                    node_id=node_id,
                    node_type="symbol",
                    kind=f"slither_ssa_{role}",
                    file_path=graph.file_path,
                    line_start=record.line,
                    line_end=record.line,
                    text=name[:300],
                    attributes={
                        "name": name,
                        "role": role,
                        "function": record.function,
                        "instruction": record.instruction[:300],
                        "origin": "slither_python_api",
                    },
                )
            )
            relation = "slither_reads" if role == "read" else "slither_defines"
            graph.edges.append(
                GraphEdge(
                    source=source_node.node_id,
                    target=node_id,
                    relation=relation,
                    attributes={"function": record.function},
                )
            )
            return node_id

        read_ids = [add_operand(name, "read") for name in record.reads]
        write_ids = [add_operand(name, "write") for name in record.writes]
        for read_id in read_ids:
            for write_id in write_ids:
                graph.edges.append(
                    GraphEdge(
                        source=read_id,
                        target=write_id,
                        relation="slither_data_dep",
                        attributes={"function": record.function},
                    )
                )

    graph.validate()
    return graph


def _variable_name(variable: Any) -> str:
    name = getattr(variable, "name", None)
    return str(name if name is not None else variable)


def extract_slither_ir_records(solidity_file: str) -> list[SlitherIRRecord]:
    """Compile/parse Solidity with Slither and extract function-node IR operands.

    The Slither package and a compatible solc binary must already be installed.
    This function must only be run on trusted source fixtures; no EVM execution
    or package installation is performed here.
    """
    try:
        from slither import Slither
    except ImportError as exc:
        raise RuntimeError(
            "Slither is optional; install slither-analyzer in the analysis environment"
        ) from exc

    slither = Slither(solidity_file)
    records: list[SlitherIRRecord] = []
    for contract in slither.contracts:
        functions = getattr(contract, "functions_and_modifiers_declared", [])
        for function in functions:
            function_name = str(getattr(function, "full_name", function.name))
            for node in getattr(function, "nodes", []):
                source_mapping = getattr(node, "source_mapping", None)
                lines = sorted(getattr(source_mapping, "lines", []) or [])
                if not lines:
                    continue
                for operation in getattr(node, "irs", []):
                    reads = tuple(
                        _variable_name(item)
                        for item in (getattr(operation, "read", []) or [])
                    )
                    lvalue = getattr(operation, "lvalue", None)
                    writes = (_variable_name(lvalue),) if lvalue is not None else ()
                    records.append(
                        SlitherIRRecord(
                            line=int(lines[0]),
                            function=function_name,
                            instruction=str(operation),
                            reads=reads,
                            writes=writes,
                        )
                    )
    return records


def attach_slither_from_source(graph: CodeGraph, solidity_file: str) -> CodeGraph:
    if graph.language != "solidity":
        raise ValueError("Slither SSA extraction requires a Solidity graph")
    return attach_slither_ir_records(
        graph, extract_slither_ir_records(solidity_file)
    )
