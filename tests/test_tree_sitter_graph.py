from services.graph_ml.extractor import extract_code_graph, normalize_language
from services.graph_ml.sink_candidates import find_sink_candidates


def test_python_extractor_builds_ast_call_cfg_and_approximate_dfg():
    source = """def run_task(command):
    import subprocess
    subprocess.run(command)
    result = command
    return result
"""
    graph = extract_code_graph(source, "worker.py")

    assert graph.language == "python"
    assert any(node.node_type == "syntax" and node.kind == "function_definition" for node in graph.nodes)
    assert any(node.node_type == "call" for node in graph.nodes)
    assert any(edge.relation == "contains" for edge in graph.edges)
    assert any(edge.relation == "cfg_next" for edge in graph.edges)
    assert any(edge.relation == "data_dep" for edge in graph.edges)
    assert any(candidate.rule_id == "PY-EXEC-001" for candidate in find_sink_candidates(graph))
    assert graph.syntax_has_errors is False


def test_javascript_extractor_detects_child_process_execution_candidate():
    source = """function install(command) {
  child_process.exec(command);
}
"""
    graph = extract_code_graph(source, "install.js")
    candidates = find_sink_candidates(graph)

    assert graph.language == "javascript"
    assert any(candidate.sink_symbol == "child_process.exec" for candidate in candidates)


def test_solidity_parser_supports_low_level_call_candidate():
    source = """pragma solidity ^0.8.20;
contract Wallet {
    function send(address payable recipient) public {
        recipient.call{value: 1}("");
    }
}
"""
    graph = extract_code_graph(source, "Wallet.sol")
    candidates = find_sink_candidates(graph)

    assert graph.language == "solidity"
    assert any(candidate.rule_id == "SOL-CALL-002" for candidate in candidates)


def test_extension_and_language_aliases_are_explicit():
    assert normalize_language("module.ts") == "typescript"
    assert normalize_language("module.py", "py") == "python"
    assert normalize_language("Vault.sol") == "solidity"
