"""Train graph-level contract/property classification using the heterogeneous GNN.

This trainer is separate from node-level vulnerability localization. It trains
only on the train split, chooses checkpoints by validation average precision,
and exports predictions for all three splits. The benchmark CLI performs
validation-only threshold selection and held-out test reporting afterwards.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eval.benchmark import validate_training_dataset_manifest
from services.graph_ml.dataset import ContractTrainingSample, load_contract_training_jsonl
from services.graph_ml.pyg_adapter import FEATURE_DIM, to_pyg_heterodata

GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _predict(
    samples: list[ContractTrainingSample],
    model: Any,
    device: Any,
    torch: Any,
    *,
    model_id: str,
    source_commit: str,
    dataset_sha256: str,
) -> list[dict[str, Any]]:
    predictions: list[dict[str, Any]] = []
    model.eval()
    with torch.no_grad():
        for sample in samples:
            bundle = to_pyg_heterodata(sample.graph)
            data = bundle.data.to(device)
            logits, _ = model(data)
            probability = float(torch.sigmoid(logits["graph"].reshape(-1)[0]).cpu().item())
            predictions.append({
                "sample_id": sample.sample_id,
                "group_id": sample.group_id,
                "dataset_id": sample.dataset_id,
                "split": sample.split,
                "label": sample.label,
                "score": probability,
                "model_id": model_id,
                "source_commit": source_commit,
                "dataset_sha256": dataset_sha256,
            })
    return predictions


def _average_precision(predictions: list[dict[str, Any]]) -> float:
    from eval.benchmark import compute_metrics

    labels = [int(item["label"]) for item in predictions]
    scores = [float(item["score"]) for item in predictions]
    return float(compute_metrics(labels, scores, threshold=0.5)["average_precision"])


def train(args: argparse.Namespace) -> dict[str, Any]:
    if not GIT_SHA_RE.fullmatch(args.source_commit):
        raise ValueError("--source-commit must be a 7-40 character hexadecimal Git SHA")

    dataset_path = Path(args.dataset)
    samples = load_contract_training_jsonl(dataset_path)
    reviewed_manifest, manifest_sha256 = validate_training_dataset_manifest(
        args.manifest, dataset_path, samples[0].dataset_id
    )
    dataset_sha256 = hashlib.sha256(dataset_path.read_bytes()).hexdigest()

    try:
        import torch
        import torch.nn.functional as F
        from torch_geometric.data import HeteroData  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("install PyTorch and PyG using the optional gnn dependencies") from exc

    from services.graph_ml.model import HeterogeneousCodeSliceScorer, build_scorer_from_checkpoint

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    if hasattr(torch.backends, "cudnn"):
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

    partitions = {
        name: [sample for sample in samples if sample.split == name]
        for name in ("train", "validation", "test")
    }
    train_samples = partitions["train"]
    train_positive = sum(item.label for item in train_samples)
    train_negative = len(train_samples) - train_positive
    if train_positive == 0 or train_negative == 0:
        raise ValueError("training split must contain positive and negative contracts")

    first_bundle = to_pyg_heterodata(train_samples[0].graph)
    node_types, edge_types = first_bundle.data.metadata()
    model = HeterogeneousCodeSliceScorer(
        node_types=node_types,
        edge_types=edge_types,
        feature_dim=FEATURE_DIM,
        hidden_dim=args.hidden_dim,
        heads=args.heads,
    )
    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay
    )
    pos_weight = torch.tensor(
        [train_negative / train_positive], dtype=torch.float32, device=device
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    training_config = {
        "epochs": args.epochs, "patience": args.patience,
        "hidden_dim": args.hidden_dim, "heads": args.heads,
        "learning_rate": args.learning_rate, "weight_decay": args.weight_decay,
        "seed": args.seed, "pos_weight": train_negative / train_positive,
        "loss": "binary_cross_entropy_with_logits",
        "checkpoint_selection": "validation_average_precision",
        "graph_pooling": "mean_syntax_node_embedding",
    }
    training_config_sha256 = hashlib.sha256(
        json.dumps(training_config, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    dataset_slug = re.sub(r"[^a-z0-9]+", "-", samples[0].dataset_id.lower()).strip("-")
    model_id = f"{dataset_slug}-rgcn-gatv2-seed{args.seed}-{args.source_commit[:8]}"
    best_validation_ap = -1.0
    best_epoch = 0
    stale_epochs = 0
    history: list[dict[str, float | int]] = []

    for epoch in range(1, args.epochs + 1):
        model.train()
        order = list(train_samples)
        random.shuffle(order)
        total_loss = 0.0
        steps = 0
        for sample in order:
            bundle = to_pyg_heterodata(sample.graph)
            data = bundle.data.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits, _ = model(data)
            target = torch.tensor([sample.label], dtype=torch.float32, device=device)
            loss = F.binary_cross_entropy_with_logits(
                logits["graph"].reshape(-1), target, pos_weight=pos_weight
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu().item())
            steps += 1

        validation_predictions = _predict(
            partitions["validation"], model, device, torch,
            model_id=model_id, source_commit=args.source_commit,
            dataset_sha256=dataset_sha256,
        )
        validation_ap = _average_precision(validation_predictions)
        record = {
            "epoch": epoch,
            "mean_contract_loss": total_loss / max(steps, 1),
            "validation_average_precision": validation_ap,
        }
        history.append(record)
        print(json.dumps(record, sort_keys=True))

        if validation_ap > best_validation_ap:
            best_validation_ap = validation_ap
            best_epoch = epoch
            stale_epochs = 0
            checkpoint = {
                "model_state_dict": model.state_dict(),
                "metadata": {
                    "node_types": list(node_types),
                    "edge_types": [list(item) for item in edge_types],
                    "feature_dim": FEATURE_DIM,
                    "hidden_dim": args.hidden_dim,
                    "heads": args.heads,
                    "graph_pooling": "mean_syntax_node_embedding",
                },
                "model_version": "rgcn-gatv2-contract-0.2.0",
                "task": "contract_property_binary_classification",
                "dataset_id": samples[0].dataset_id,
                "dataset_sha256": dataset_sha256,
                "dataset_manifest_sha256": manifest_sha256,
                "source_commit": args.source_commit,
                "training_config": training_config,
                "training_config_sha256": training_config_sha256,
                "seed": args.seed,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            torch.save(checkpoint, output_path)
        else:
            stale_epochs += 1
            if stale_epochs >= args.patience:
                break

    best_checkpoint = torch.load(output_path, map_location=device, weights_only=False)
    model = build_scorer_from_checkpoint(best_checkpoint, map_location=device)
    predictions = []
    for split in ("train", "validation", "test"):
        predictions.extend(_predict(
            partitions[split], model, device, torch,
            model_id=model_id, source_commit=args.source_commit,
            dataset_sha256=dataset_sha256,
        ))

    predictions_path = output_path.with_suffix(".predictions.jsonl")
    predictions_path.write_text(
        "".join(json.dumps(item, sort_keys=True, allow_nan=False) + "\n" for item in predictions),
        encoding="utf-8",
    )
    result = {
        "model_id": model_id,
        "model_version": "rgcn-gatv2-contract-0.2.0",
        "task": "contract_property_binary_classification",
        "dataset_id": samples[0].dataset_id,
        "dataset_sha256": dataset_sha256,
        "dataset_manifest_sha256": manifest_sha256,
        "source_commit": args.source_commit,
        "training_config": training_config,
        "training_config_sha256": training_config_sha256,
        "runtime": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "torch": torch.__version__,
            "torch_geometric": __import__("torch_geometric").__version__,
            "device": str(device),
            "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else None,
        },
        "seed": args.seed,
        "device": str(device),
        "best_epoch": best_epoch,
        "best_validation_average_precision": best_validation_ap,
        "sample_counts": {name: len(partitions[name]) for name in partitions},
        "group_counts": {
            name: len({item.group_id for item in partitions[name]}) for name in partitions
        },
        "prediction_file": str(predictions_path),
        "prediction_file_sha256": hashlib.sha256(predictions_path.read_bytes()).hexdigest(),
        "checkpoint_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "history": history,
        "test_metrics_not_computed": True,
        "note": "Held-out test metrics must be calculated once using eval.benchmark with a reviewed dataset manifest.",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    metrics_path = output_path.with_suffix(".training.json")
    metrics_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train the graph-level HeteroGNN on a reviewed contract-property dataset."
    )
    parser.add_argument("--dataset", required=True, help="Graph-level contract JSONL")
    parser.add_argument("--manifest", required=True, help="Reviewed dataset manifest JSON; must match this exact JSONL SHA-256")
    parser.add_argument("--source-commit", required=True, help="Chain2Wire Git commit")
    parser.add_argument("--output", default="artifacts/graph-ml/contract-classifier.pt")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--hidden-dim", type=int, default=64)
    parser.add_argument("--heads", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if args.epochs < 1 or args.patience < 1:
        parser.error("--epochs and --patience must be positive")
    if args.hidden_dim < 8 or args.heads < 1:
        parser.error("--hidden-dim must be >=8 and --heads must be positive")
    result = train(args)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
