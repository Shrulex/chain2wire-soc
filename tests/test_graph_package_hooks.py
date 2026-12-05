import pytest

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.package_hooks import (
    attach_setup_py_hooks,
    extract_npm_manifest_graph,
)


def test_npm_lifecycle_hooks_are_extracted_without_execution():
    package_json = """{
  "name": "fixture-package",
  "version": "1.0.0",
  "scripts": {
    "postinstall": "node install.js",
    "test": "echo safe"
  }
}"""
    graph = extract_npm_manifest_graph(package_json)

    hooks = [node for node in graph.nodes if node.node_type == "hook"]
    assert len(hooks) == 1
    assert hooks[0].attributes["hook_name"] == "postinstall"
    assert hooks[0].attributes["execution"] == "not_executed"
    assert any(edge.relation == "executes" for edge in graph.edges)


def test_invalid_package_json_is_rejected():
    with pytest.raises(ValueError, match="invalid package.json"):
        extract_npm_manifest_graph("{invalid")


def test_setup_py_custom_install_indicators_are_attached_to_syntax():
    source = """from setuptools import setup
cmdclass = {"install": CustomInstall}
setup(name="sample", cmdclass=cmdclass)
"""
    graph = extract_code_graph(source, "setup.py")
    enriched = attach_setup_py_hooks(graph, source)
    hooks = [node for node in enriched.nodes if node.node_type == "hook"]

    assert hooks
    assert all(node.attributes["execution"] == "not_executed" for node in hooks)
    assert any(edge.relation == "declares" for edge in enriched.edges)
