from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.project import extract_file_graph, merge_code_graphs


def test_setup_py_file_graph_attaches_hooks():
    source = "from setuptools import setup\nsetup(name='demo', cmdclass={'install': Custom})\n"
    graph = extract_file_graph("setup.py", source)
    assert any(node.node_type == "hook" for node in graph.nodes)


def test_merge_file_graphs_preserves_ids_and_validates_edges():
    first = extract_code_graph("x = 1\n", "a.py")
    second = extract_code_graph("const x = 2;\n", "b.js")
    merged = merge_code_graphs([first, second])

    assert merged.language == "mixed"
    assert len(merged.nodes) == len(first.nodes) + len(second.nodes)
    merged.validate()
