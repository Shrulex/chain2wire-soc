"""Optional supervised TCN + GraphSAGE training runner.

Requires PyTorch/PyG and an approved, group-disjoint flow-window dataset.
No capture files, weights, or remote models are downloaded by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from services.wire_ml.dataset import FlowTrainingSample, load_flow_jsonl
from services.wire_ml.topology import build_host_interaction_graph


def _tensor_batch(
    sample: FlowTrainingSample,
    torch: Any,
    device: Any,
) -> tuple[tuple[Any, ...], Any]:
    window = sample.window
    sequence = torch.tensor(
        [[
            list(window.packet_size_signed_log),
            list(window.inter_arrival_log_ms),
            list(window.direction),
        ]],
        dtype=torch.float32,
        device=device,
    )
    mask = torch.tensor(
        [list(window.mask)], dtype=torch.float32, device=device
    )
    topology = build_host_interaction_graph([window])
    host_features = torch.tensor(
        topology.node_features, dtype=torch.float32, device=device
    )
    edge_index = torch.tensor(
        topology.edge_index, dtype=torch.long, device=device
    )
    src_index = torch.tensor(
        topology.flow_src_index, dtype=torch.long, device=device
    )
    dst_index = torch.tensor(
        topology.flow_dst_index, dtype=torch.long, device=device
    )
    label = torch.tensor([sample.target_label], dtype=torch.float32, device=device)
    return (
        sequence,
        mask,
        host_features,
        edge_index,
        src_index,
        dst_index,
    ), label


def _average_precision(scores: list[float], labels: list[int]) -> float:
    if not scores or len(set(labels)) < 2:
        raise ValueError("average precision requires positive and negative labels")
    try:
        from sklearn.metrics import average_precision_score
    except ImportError as exc:
        raise RuntimeError("install the optional gnn extra for average precision") from exc
    return float(average_precision_score(labels, scores))


def _evaluate(samples, model, torch, device):
    model.eval()
    scores: list[float] = []
    labels: list[int] = []
    with torch.no_grad():
        for sample in samples:
            inputs, target = _tensor_batch(sample, torch, device)
            logits = model(*inputs)
            scores.append(float(torch.sigmoid(logits)[0].cpu().item()))
            labels.append(sample.target_label)
    return _average_precision(scores, labels), scores, labels


def train(args: argparse.Namespace) -> dict[str, Any]:
    try:
        import torch
        import torch.nn.functional as F
    except ImportError as exc:
        raise RuntimeError("install the optional gnn extra in a suitable free runtime") from exc

    from services.wire_ml.model import TemporalGraphFlowDetector

    dataset_path = Path(args.dataset)
    samples = load_flow_jsonl(dataset_path)
    train_samples = [sample for sample in samples if sample.split == "train"]
    validation_samples = [sample for sample in samples if sample.split == "validation"]
    test_samples = [sample for sample in samples if sample.split == "test"]

    train_labels = [sample.target_label for sample in train_samples]
    positives = sum(train_labels)
    negatives = len(train_labels) - positives
    if positives == 0 or negatives == 0:
        raise ValueError("training split must contain both binary classes")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    device = torch.device(
        "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    )
    model = TemporalGraphFlowDetector(
        hidden_dim=args.hidden_dim,
        tcn_levels=args.tcn_levels,
        dropout=args.dropout,
    ).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    positive_weight = torch.tensor(
        [negatives / positives], dtype=torch.float32, device=device
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    best_validation_ap = -1.0
    history: list[dict[str, float | int]] = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        order = list(train_samples)
        random.shuffle(order)
        losses: list[float] = []
        for sample in order:
            inputs, target = _tensor_batch(sample, torch, device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(*inputs)
            loss = F.binary_cross_entropy_with_logits(
                logits, target, pos_weight=positive_weight
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            losses.append(float(loss.detach().cpu().item()))

        validation_ap, _, _ = _evaluate(
            validation_samples, model, torch, device
        )
        record = {
            "epoch": epoch,
            "mean_train_loss": sum(losses) / len(losses),
            "validation_average_precision": validation_ap,
        }
        history.append(record)
        print(json.dumps(record, sort_keys=True))

        if validation_ap > best_validation_ap:
            best_validation_ap = validation_ap
            checkpoint = {
                "model_state_dict": model.state_dict(),
                "metadata": {
                    "model_version": "tcn-graphsage-0.1.0",
                    "feature_version": "0.1.0",
                    "sequence_channels": 3,
                    "host_feature_dim": 8,
                    "hidden_dim": args.hidden_dim,
                    "tcn_levels": args.tcn_levels,
                    "dropout": args.dropout,
                    "seed": args.seed,
                    "dataset_sha256": hashlib.sha256(
                        dataset_path.read_bytes()
                    ).hexdigest(),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            }
            torch.save(checkpoint, output_path)

    checkpoint = torch.load(output_path, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    test_ap, test_scores, test_labels = _evaluate(
        test_samples, model, torch, device
    )
    result = {
        "model_version": "tcn-graphsage-0.1.0",
        "checkpoint": str(output_path),
        "dataset_sha256": checkpoint["metadata"]["dataset_sha256"],
        "seed": args.seed,
        "device": str(device),
        "best_validation_average_precision": best_validation_ap,
        "held_out_test_average_precision": test_ap,
        "test_examples": len(test_labels),
        "test_scores": test_scores,
        "test_labels": test_labels,
        "history": history,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    output_path.with_suffix(".metrics.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--output", default="artifacts/wire-ml/best.pt")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--hidden-dim", type=int, default=64)
    parser.add_argument("--tcn-levels", type=int, default=3)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if args.epochs < 1 or args.hidden_dim < 8 or args.tcn_levels < 1:
        parser.error("epochs, hidden-dim, and tcn-levels must be positive")
    train(args)


if __name__ == "__main__":
    main()
