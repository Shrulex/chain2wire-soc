import json
from argparse import Namespace

import pytest

from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.train_gnn import train


def _write_node_dataset(path):
    rows = []
    for split in ("train", "validation", "test"):
        for index, label in enumerate((0, 1)):
            graph = extract_code_graph(
                f"def f{index}():\n    value = {index}\n    return value\n",
                f"{split}-{index}.py",
            )
            syntax_nodes = [node for node in graph.nodes if node.node_type == "syntax"]
            rows.append({
                "group_id": f"{split}-independent-group-{index}",
                "split": split,
                "dataset_id": "review-gate-test-v1",
                "graph": graph.to_dict(),
                "labels": {syntax_nodes[0].node_id: label},
            })
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_node_gnn_training_fails_closed_without_reviewed_manifest(tmp_path):
    dataset = tmp_path / "graphs.jsonl"
    _write_node_dataset(dataset)
    args = Namespace(
        dataset=str(dataset),
        manifest=str(tmp_path / "missing-manifest.json"),
        source_commit="0123456789abcdef0123456789abcdef01234567",
    )

    with pytest.raises(FileNotFoundError):
        train(args)


def test_node_gnn_training_rejects_invalid_source_commit_before_loading_data(tmp_path):
    args = Namespace(
        dataset=str(tmp_path / "does-not-exist.jsonl"),
        manifest=str(tmp_path / "does-not-exist-manifest.json"),
        source_commit="not-a-git-sha",
    )

    with pytest.raises(ValueError, match="source-commit"):
        train(args)
