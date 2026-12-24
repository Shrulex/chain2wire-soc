"""Train the heterogeneous R-GCN/GATv2 scorer from a leakage-checked JSONL manifest.

This script is optional and intentionally not imported by the CPU API. It does
not download datasets or base models. All training data must be curated,
licensed, checksummed, and split before invocation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eval.benchmark import validate_training_dataset_manifest
from services.graph_ml.dataset import CodeTrainingSample, load_training_jsonl
from services.graph_ml.pyg_adapter import FEATURE_DIM, to_pyg_heterodata


def _labels_for_graph(sample: CodeTrainingSample, node_ids: list[str], torch: Any):
    positions = [
        (index, sample.labels[node_id])
        for index, node_id in enumerate(node_ids)
        if node_id in sample.labels
    ]
    if not positions:
        return None
    indices = torch.tensor([item[0] for item in positions], dtype=torch.long)
    labels = torch.tensor([item[1] for item in positions], dtype=torch.float32)
    return indices, labels


def _predict(
    samples: list[CodeTrainingSample],
    model: Any,
    device: Any,
    torch: Any,
) -> tuple[list[float], list[int]]:
    probabilities: list[float] = []
    labels: list[int] = []
    model.eval()
    with torch.no_grad():
        for sample in samples:
            bundle = to_pyg_heterodata(sample.graph)
            data = bundle.data.to(device)
            logits, _ = model(data)
            mapped = _labels_for_graph(
                sample, bundle.node_ids_by_type["syntax"], torch
            )
            if mapped is None:
                continue
            indices, local_labels = mapped
            local_scores = torch.sigmoid(logits["syntax"][indices.to(device)])
            probabilities.extend(local_scores.detach().cpu().tolist())
            labels.extend(local_labels.tolist())
    return probabilities, labels


def _average_precision(probabilities: list[float], labels: list[int]) -> float:
    if not probabilities or len(set(labels)) < 2:
        raise ValueError("PR-AUC requires labeled positive and negative examples")
    try:
        from sklearn.metrics import average_precision_score
    except ImportError as exc:
        raise RuntimeError("install the gnn extra to calculate PR-AUC") from exc
    return float(average_precision_score(labels, probabilities))


def train(args: argparse.Namespace) -> dict[str, Any]:
    if not __import__("re").fullmatch(r"[0-9a-fA-F]{7,40}", args.source_commit):
        raise ValueError("--source-commit must be a 7-40 character hexadecimal Git SHA")

    dataset_path = Path(args.dataset)
    samples = load_training_jsonl(dataset_path)
    reviewed_manifest, manifest_sha256 = validate_training_dataset_manifest(
        args.manifest, dataset_path, samples[0].dataset_id
    )
    dataset_sha256 = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    train_samples = [sample for sample in samples if sample.split == "train"]
    validation_samples = [sample for sample in samples if sample.split == "validation"]
    test_samples = [sample for sample in samples if sample.split == "test"]
    partitions = {
        "train": train_samples,
        "validation": validation_samples,
        "test": test_samples,
    }
    for split_name, split_samples in partitions.items():
        if not split_samples:
            raise ValueError(f"{split_name} split must not be empty")
        split_labels = [value for sample in split_samples for value in sample.labels.values()]
        if set(split_labels) != {0, 1}:
            raise ValueError(f"{split_name} split must contain both binary node labels")
        for label in (0, 1):
            independent_groups = {
                sample.group_id for sample in split_samples
                if label in sample.labels.values()
            }
            if len(independent_groups) < 2:
                raise ValueError(
                    f"{split_name} split must represent node label {label} in at least two independent groups"
                )

    first_bundle = to_pyg_heterodata(train_samples[0].graph)
    expected_metadata = first_bundle.data.metadata()
    for sample in samples[1:]:
        metadata = to_pyg_heterodata(sample.graph).data.metadata()
        if metadata != expected_metadata:
            raise ValueError(
                "all graph samples must share identical node and edge type schemas"
            )

    try:
        import torch
        import torch.nn.functional as F
        from torch_geometric.data import HeteroData  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("install PyTorch and PyG using the gnn extra") from exc

    from services.graph_ml.model import HeterogeneousCodeSliceScorer

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    node_types, edge_types = expected_metadata
    model = HeterogeneousCodeSliceScorer(
        node_types=node_types,
        edge_types=edge_types,
        feature_dim=FEATURE_DIM,
        hidden_dim=args.hidden_dim,
        heads=args.heads,
    )
    device = torch.device(
        "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    )
    model.to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay
    )

    positive = sum(
        value for sample in train_samples for value in sample.labels.values()
    )
    total = sum(len(sample.labels) for sample in train_samples)
    negative = total - positive
    if positive == 0 or negative == 0:
        raise ValueError("training split must contain both positive and negative labels")
    pos_weight = torch.tensor([negative / positive], dtype=torch.float32, device=device)

    best_validation_ap = -1.0
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    history: list[dict[str, float | int]] = []

    for epoch in range(1, args.epochs + 1):
        model.train()
        order = list(train_samples)
        random.shuffle(order)
        total_loss = 0.0
        graph_steps = 0

        for sample in order:
            bundle = to_pyg_heterodata(sample.graph)
            data = bundle.data.to(device)
            mapped = _labels_for_graph(
                sample, bundle.node_ids_by_type["syntax"], torch
            )
            if mapped is None:
                continue
            indices, labels = mapped
            if len(indices) == 0:
                continue

            optimizer.zero_grad(set_to_none=True)
            logits, _ = model(data)
            selected_logits = logits["syntax"][indices.to(device)]
            loss = F.binary_cross_entropy_with_logits(
                selected_logits,
                labels.to(device),
                pos_weight=pos_weight,
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu().item())
            graph_steps += 1

        if graph_steps == 0:
            raise ValueError("no syntax-node labels matched training graphs")
        validation_probabilities, validation_labels = _predict(
            validation_samples, model, device, torch
        )
        validation_ap = _average_precision(
            validation_probabilities, validation_labels
        )
        record = {
            "epoch": epoch,
            "mean_graph_loss": total_loss / graph_steps,
            "validation_average_precision": validation_ap,
        }
        history.append(record)
        print(json.dumps(record, sort_keys=True))

        if validation_ap > best_validation_ap:
            best_validation_ap = validation_ap
            checkpoint = {
                "model_state_dict": model.state_dict(),
                "metadata": {
                    "node_types": list(node_types),
                    "edge_types": [list(item) for item in edge_types],
                    "feature_dim": FEATURE_DIM,
                    "hidden_dim": args.hidden_dim,
                    "heads": args.heads,
                },
                "model_version": "rgcn-gatv2-0.1.0",
                "schema_version": "0.1.0",
                "seed": args.seed,
                "dataset_sha256": dataset_sha256,
                "dataset_manifest_sha256": manifest_sha256,
                "dataset_id": samples[0].dataset_id,
                "source_commit": args.source_commit.lower(),
                "license_review": reviewed_manifest["license_review"],
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            torch.save(checkpoint, output_path)

    best_checkpoint = torch.load(output_path, map_location=device, weights_only=False)
    model.load_state_dict(best_checkpoint["model_state_dict"])
    test_probabilities, test_labels = _predict(test_samples, model, device, torch)
    test_ap = _average_precision(test_probabilities, test_labels)
    result = {
        "model_version": "rgcn-gatv2-0.1.0",
        "checkpoint": str(output_path),
        "dataset_sha256": dataset_sha256,
        "dataset_manifest_sha256": manifest_sha256,
        "dataset_id": samples[0].dataset_id,
        "source_commit": args.source_commit.lower(),
        "seed": args.seed,
        "best_validation_average_precision": best_validation_ap,
        "held_out_test_average_precision": test_ap,
        "history": history,
        "device": str(device),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result_path = output_path.with_suffix(".metrics.json")
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, help="Curated graph-label JSONL")
    parser.add_argument("--manifest", required=True, help="Reviewed dataset manifest bound to exact JSONL SHA-256")
    parser.add_argument("--source-commit", required=True, help="Chain2Wire source Git commit SHA")
    parser.add_argument("--output", default="artifacts/graph-ml/best.pt")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--hidden-dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("--epochs must be positive")
    if args.hidden_dim < 8 or args.heads < 1:
        parser.error("--hidden-dim must be >=8 and --heads must be positive")
    result = train(args)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
