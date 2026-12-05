import pytest

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.scoring import score_sink_candidates
from services.graph_ml.sink_candidates import find_sink_candidates


def test_call_sink_uses_score_from_corresponding_syntax_node():
    graph = extract_code_graph(
        "import subprocess\nsubprocess.run(['echo', 'ok'])\n",
        "worker.py",
    )
    candidates = find_sink_candidates(graph)
    assert candidates

    candidate = candidates[0]
    call_edge = next(
        edge for edge in graph.edges
        if edge.relation == "contains_call" and edge.target == candidate.node_id
    )
    syntax_nodes = [
        node.node_id for node in graph.nodes if node.node_type == "syntax"
    ]
    scores = [0.05] * len(syntax_nodes)
    scores[syntax_nodes.index(call_edge.source)] = 0.93

    scored = score_sink_candidates(graph, candidates, syntax_nodes, scores)
    assert len(scored) == 1
    assert scored[0].syntax_node_id == call_edge.source
    assert scored[0].score == pytest.approx(0.93)


def test_scoring_rejects_invalid_probability_values():
    graph = extract_code_graph("subprocess.run([])\n", "worker.py")
    candidates = find_sink_candidates(graph)
    syntax_nodes = [
        node.node_id for node in graph.nodes if node.node_type == "syntax"
    ]
    with pytest.raises(ValueError, match="finite and in"):
        score_sink_candidates(graph, candidates, syntax_nodes, [1.5] * len(syntax_nodes))
