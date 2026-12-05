"""Map call-site candidates to the syntax nodes that carry training labels."""
from __future__ import annotations

import math
from dataclasses import dataclass

from services.graph_ml.ir import CodeGraph
from services.graph_ml.sink_candidates import SinkCandidate


@dataclass(frozen=True, slots=True)
class ScoredSinkCandidate:
    candidate: SinkCandidate
    syntax_node_id: str
    score: float


def score_sink_candidates(
    graph: CodeGraph,
    candidates: list[SinkCandidate],
    syntax_node_ids: list[str],
    syntax_scores: list[float],
) -> list[ScoredSinkCandidate]:
    """Attach trained syntax-node probabilities to call-site sink evidence."""
    if len(syntax_node_ids) != len(syntax_scores):
        raise ValueError("syntax node IDs and scores must have equal lengths")
    syntax_positions = {
        node_id: index for index, node_id in enumerate(syntax_node_ids)
    }
    call_to_syntax = {
        edge.target: edge.source
        for edge in graph.edges
        if edge.relation == "contains_call"
    }

    scored: list[ScoredSinkCandidate] = []
    for candidate in candidates:
        syntax_node_id = call_to_syntax.get(candidate.node_id)
        if syntax_node_id is None or syntax_node_id not in syntax_positions:
            continue
        score = float(syntax_scores[syntax_positions[syntax_node_id]])
        if not math.isfinite(score) or score < 0.0 or score > 1.0:
            raise ValueError("model probabilities must be finite and in [0, 1]")
        scored.append(
            ScoredSinkCandidate(candidate, syntax_node_id, score)
        )
    return scored
