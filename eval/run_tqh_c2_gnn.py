"""Train/evaluate a flow-edge GraphSAGE detector on TQH-C2.

Train: Testbeds A/B/C except predeclared validation cells.
Validation: A/B/C cells with interval=3600s and jitter=70%.
Test: all Testbed D (Merlin HTTP/2 TLS) cells, unseen by group.

The graph is a transductive per-capture snapshot: IP strings are used only as
ephemeral node keys. They are never model features, saved, or emitted. Flow
labels are edge targets; node features are unsupervised endpoint aggregates.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from torch_geometric.data import Data
from torch_geometric.loader import DataLoader

from eval.run_tqh_c2_tta import (
    _bootstrap_group_intervals,
    _load_archives,
    binary_eligible_mask,
    derive_features,
    labels_from_frame,
    metrics,
    select_threshold,
)
from services.wire_ml.flow_gnn import FlowInteractionGraphSAGE

OUTPUT = Path("artifacts/tqh-c2-gnn")
SEEDS = (42, 43, 44)
FEATURE_DIM = 5
NODE_FEATURE_DIM = 8


@dataclass
class GraphRecord:
    capture_id: str
    node_features: np.ndarray
    edge_index: np.ndarray
    edge_label_index: np.ndarray
    edge_features: np.ndarray
    labels: np.ndarray
    context_flow_count: int
    unseen_endpoint_count: int

    def to_data(self, node_scaler: StandardScaler, edge_scaler: StandardScaler) -> Data:
        node_x = node_scaler.transform(self.node_features)
        edge_x = edge_scaler.transform(self.edge_features)
        return Data(
            x=torch.tensor(node_x, dtype=torch.float32),
            edge_index=torch.tensor(self.edge_index, dtype=torch.long),
            edge_label_index=torch.tensor(self.edge_label_index, dtype=torch.long),
            edge_attr=torch.tensor(edge_x, dtype=torch.float32),
            y=torch.tensor(self.labels, dtype=torch.float32),
            num_nodes=len(node_x),
            capture_id=self.capture_id,
        )


def build_capture_graphs(
    frame: pd.DataFrame,
    edge_features: np.ndarray,
    labels: np.ndarray,
    *,
    warmup_fraction: float = 0.2,
) -> list[GraphRecord]:
    """Build causal capture graphs using only the initial warmup flows as context."""
    if len(frame) != len(edge_features) or len(frame) != len(labels):
        raise ValueError("frame, edge features and labels must be aligned")
    if not 0.0 < warmup_fraction < 1.0:
        raise ValueError("warmup_fraction must be strictly between 0 and 1")
    graphs: list[GraphRecord] = []
    for capture_id, positions in frame.groupby("capture_id", sort=True).indices.items():
        indexes = np.asarray(positions, dtype=np.int64)
        group = frame.iloc[indexes].copy()
        group["_feature_row"] = indexes
        group = group.sort_values("ts", kind="mergesort").reset_index(drop=True)
        context_count = max(1, int(len(group) * warmup_fraction))
        if context_count >= len(group):
            raise ValueError(f"capture {capture_id} has no post-warmup target flows")
        context = group.iloc[:context_count]
        target = group.iloc[context_count:]
        context_positions = context["_feature_row"].to_numpy(dtype=np.int64)
        target_positions = target["_feature_row"].to_numpy(dtype=np.int64)
        flow_x = edge_features[target_positions]
        flow_y = labels[target_positions]

        endpoints = sorted(
            set(group["orig_h"].astype(str)) | set(group["resp_h"].astype(str))
        )
        node_index = {address: index for index, address in enumerate(endpoints)}
        stats = {
            address: {
                "out_bytes": 0.0, "in_bytes": 0.0,
                "out_flows": 0.0, "in_flows": 0.0,
                "peers": set(), "ports": set(),
                "durations": [], "packets_per_second": [],
            }
            for address in endpoints
        }
        context_src: list[int] = []
        context_dst: list[int] = []
        for row in context.itertuples(index=False):
            source = str(row.orig_h)
            destination = str(row.resp_h)
            context_src.append(node_index[source])
            context_dst.append(node_index[destination])
            orig_bytes = max(float(row.orig_bytes or 0.0), 0.0)
            resp_bytes = max(float(row.resp_bytes or 0.0), 0.0)
            orig_packets = max(float(row.orig_pkts or 0.0), 0.0)
            resp_packets = max(float(row.resp_pkts or 0.0), 0.0)
            duration = max(float(row.duration or 0.0), 1e-6)
            total_packets = orig_packets + resp_packets
            source_stats = stats[source]
            destination_stats = stats[destination]
            source_stats["out_bytes"] += orig_bytes
            source_stats["in_bytes"] += resp_bytes
            source_stats["out_flows"] += 1.0
            source_stats["peers"].add(destination)
            source_stats["ports"].add(int(row.resp_p or 0))
            source_stats["durations"].append(duration)
            source_stats["packets_per_second"].append(total_packets / duration)
            destination_stats["in_bytes"] += orig_bytes
            destination_stats["out_bytes"] += resp_bytes
            destination_stats["in_flows"] += 1.0
            destination_stats["peers"].add(source)
            destination_stats["ports"].add(int(row.orig_p or 0))
            destination_stats["durations"].append(duration)
            destination_stats["packets_per_second"].append(total_packets / duration)

        node_rows: list[list[float]] = []
        for address in endpoints:
            item = stats[address]
            durations = item["durations"]
            pps = item["packets_per_second"]
            node_rows.append([
                np.log1p(item["out_flows"]),
                np.log1p(item["in_flows"]),
                np.log1p(item["out_bytes"]),
                np.log1p(item["in_bytes"]),
                np.log1p(len(item["peers"])),
                np.log1p(len(item["ports"])),
                np.log1p(float(np.mean(durations)) if durations else 0.0),
                np.log1p(float(np.mean(pps)) if pps else 0.0),
            ])
        context_src_array = np.asarray(context_src, dtype=np.int64)
        context_dst_array = np.asarray(context_dst, dtype=np.int64)
        adjacency = np.concatenate([
            np.stack([context_src_array, context_dst_array], axis=0),
            np.stack([context_dst_array, context_src_array], axis=0),
        ], axis=1)
        target_src = np.asarray(
            [node_index[str(value)] for value in target["orig_h"]], dtype=np.int64
        )
        target_dst = np.asarray(
            [node_index[str(value)] for value in target["resp_h"]], dtype=np.int64
        )
        seen_endpoints = set(context["orig_h"].astype(str)) | set(context["resp_h"].astype(str))
        unseen_endpoint_count = sum(
            str(value) not in seen_endpoints
            for value in list(target["orig_h"]) + list(target["resp_h"])
        )
        graphs.append(GraphRecord(
            capture_id=str(capture_id),
            node_features=np.asarray(node_rows, dtype=np.float64),
            edge_index=adjacency,
            edge_label_index=np.stack([target_src, target_dst], axis=0),
            edge_features=np.asarray(flow_x, dtype=np.float64),
            labels=np.asarray(flow_y, dtype=np.int64),
            context_flow_count=len(context_positions),
            unseen_endpoint_count=int(unseen_endpoint_count),
        ))
    return graphs

def _filter_valid(frame: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, int]:
    recon_excluded = int((~binary_eligible_mask(frame)).sum())
    frame = frame.loc[binary_eligible_mask(frame)].reset_index(drop=True)
    features, valid = derive_features(frame)
    labels_all = labels_from_frame(frame)
    valid_frame = frame.loc[valid].copy().reset_index(drop=True)
    valid_features = features
    valid_labels = labels_all[valid]
    endpoint_valid = (
        valid_frame["orig_h"].notna().to_numpy()
        & valid_frame["resp_h"].notna().to_numpy()
        & valid_frame["orig_p"].notna().to_numpy()
        & valid_frame["resp_p"].notna().to_numpy()
    )
    valid_frame = valid_frame.loc[endpoint_valid].reset_index(drop=True)
    return valid_frame, valid_features[endpoint_valid], valid_labels[endpoint_valid], recon_excluded


def _fit_scalers(train_graphs: list[GraphRecord]) -> tuple[StandardScaler, StandardScaler]:
    node_scaler = StandardScaler()
    edge_scaler = StandardScaler()
    node_scaler.fit(np.concatenate([graph.node_features for graph in train_graphs], axis=0))
    edge_scaler.fit(np.concatenate([graph.edge_features for graph in train_graphs], axis=0))
    return node_scaler, edge_scaler


def _evaluate_graphs(graphs: list[Data], model: FlowInteractionGraphSAGE, device: torch.device):
    model.eval()
    probabilities: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    groups: list[np.ndarray] = []
    with torch.no_grad():
        for graph in graphs:
            batch = graph.to(device)
            logits = model(batch)
            probabilities.append(torch.sigmoid(logits).cpu().numpy())
            labels.append(graph.y.cpu().numpy().astype(np.int64))
            groups.append(np.repeat(graph.capture_id, graph.y.numel()))
    return np.concatenate(probabilities), np.concatenate(labels), np.concatenate(groups)


def _train_one_seed(
    train_graphs: list[Data],
    validation_graphs: list[Data],
    test_graphs: list[Data],
    *,
    seed: int,
    args: dict[str, Any],
    output_dir: Path,
    scaler_metadata: dict[str, list[float]],
    dataset_hashes: list[dict[str, Any]],
) -> dict[str, Any]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)
    torch.set_num_threads(2)
    device = torch.device("cpu")
    model = FlowInteractionGraphSAGE(
        node_feature_dim=NODE_FEATURE_DIM,
        edge_feature_dim=FEATURE_DIM,
        hidden_dim=int(args["hidden_dim"]),
        dropout=float(args["dropout"]),
    ).to(device)
    train_labels = torch.cat([graph.y for graph in train_graphs]).numpy()
    positives = int(train_labels.sum())
    negatives = int(len(train_labels) - positives)
    if not positives or not negatives:
        raise RuntimeError("training graphs must contain both classes")
    positive_weight = torch.tensor([negatives / positives], dtype=torch.float32)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=float(args["learning_rate"]),
        weight_decay=float(args["weight_decay"]),
    )
    loader = DataLoader(train_graphs, batch_size=int(args["batch_size"]), shuffle=True)
    best_ap = -1.0
    best_epoch = 0
    best_state = None
    patience = 0
    history: list[dict[str, float | int]] = []
    from sklearn.metrics import average_precision_score

    for epoch in range(1, int(args["epochs"]) + 1):
        model.train()
        losses: list[float] = []
        for batch in loader:
            batch = batch.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(batch)
            loss = F.binary_cross_entropy_with_logits(logits, batch.y, pos_weight=positive_weight)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            losses.append(float(loss.detach().cpu()))
        val_probs, val_y, _ = _evaluate_graphs(validation_graphs, model, device)
        val_ap = float(average_precision_score(val_y, val_probs))
        history.append({
            "epoch": epoch,
            "mean_train_loss": float(np.mean(losses)),
            "validation_average_precision": val_ap,
        })
        if val_ap > best_ap:
            best_ap = val_ap
            best_epoch = epoch
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
            patience = 0
        else:
            patience += 1
            if patience >= int(args["early_stopping_patience"]):
                break
    if best_state is None:
        raise RuntimeError("training did not produce a checkpoint")
    model.load_state_dict(best_state)
    model.eval()
    threshold = select_threshold(
        _evaluate_graphs(validation_graphs, model, device)[1],
        _evaluate_graphs(validation_graphs, model, device)[0],
        max_fpr=0.05,
    )
    test_probs, test_y, test_groups = _evaluate_graphs(test_graphs, model, device)
    predictions = test_probs >= threshold
    checkpoint_path = output_dir / f"flow-graphsage-seed-{seed}.pt"
    torch.save({
        "model_state_dict": model.state_dict(),
        "metadata": {
            "model": "flow-interaction-graphsage-v1",
            "seed": seed,
            "best_epoch": best_epoch,
            "best_validation_average_precision": best_ap,
            "validation_threshold": threshold,
            "config": args,
            "scalers": scaler_metadata,
            "dataset_hashes": dataset_hashes,
            "node_feature_names": ["log_out_flows", "log_in_flows", "log_out_bytes", "log_in_bytes", "log_unique_peers", "log_unique_ports", "log_mean_duration", "log_mean_packets_per_second"],
            "edge_feature_names": ["log_total_bytes", "log_total_packets", "log_duration_ms", "log_packets_per_second", "log_directional_byte_ratio"],
            "graph_protocol": "one transductive communication graph per capture; IPs are ephemeral node keys only",
        },
    }, checkpoint_path)
    result = {
        "seed": seed,
        "best_epoch": best_epoch,
        "best_validation_average_precision": best_ap,
        "validation_threshold": threshold,
        "test_average_precision": float(average_precision_score(test_y, test_probs)),
        "test_metrics": metrics(test_y, predictions),
        "test_group_bootstrap_95": _bootstrap_group_intervals(test_y, predictions, test_groups),
        "test_predictions": test_probs.tolist(),
        "test_labels": test_y.tolist(),
        "test_groups": test_groups.tolist(),
        "history": history,
        "checkpoint": checkpoint_path.name,
        "checkpoint_sha256": hashlib.sha256(checkpoint_path.read_bytes()).hexdigest(),
    }
    return result


def run() -> dict[str, Any]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tqh-c2-gnn-") as temporary:
        train_frame, test_frame, downloads = _load_archives(Path(temporary))
    validation_mask = (
        (train_frame["interval_s"].astype(float) == 3600.0)
        & (train_frame["jitter_pct"].astype(float) == 70.0)
    )
    train_frame = train_frame.reset_index(drop=True)
    validation_frame = train_frame.loc[validation_mask].reset_index(drop=True)
    training_frame = train_frame.loc[~validation_mask].reset_index(drop=True)
    if set(training_frame["capture_id"]) & set(validation_frame["capture_id"]):
        raise RuntimeError("capture leakage between training and validation")
    if set(training_frame["capture_id"]) & set(test_frame["capture_id"]):
        raise RuntimeError("capture leakage between training and test")
    if set(validation_frame["capture_id"]) & set(test_frame["capture_id"]):
        raise RuntimeError("capture leakage between validation and test")

    training_frame, train_edge_x, train_y, train_recon_excluded = _filter_valid(training_frame)
    validation_frame, validation_edge_x, validation_y, validation_recon_excluded = _filter_valid(validation_frame)
    test_frame, test_edge_x, test_y, test_recon_excluded = _filter_valid(test_frame)
    train_records = build_capture_graphs(training_frame, train_edge_x, train_y)
    validation_records = build_capture_graphs(validation_frame, validation_edge_x, validation_y)
    test_records = build_capture_graphs(test_frame, test_edge_x, test_y)
    node_scaler, edge_scaler = _fit_scalers(train_records)
    train_graphs = [record.to_data(node_scaler, edge_scaler) for record in train_records]
    validation_graphs = [record.to_data(node_scaler, edge_scaler) for record in validation_records]
    test_graphs = [record.to_data(node_scaler, edge_scaler) for record in test_records]

    # Same feature set and exact capture split for the non-graph baseline.
    train_edges = np.concatenate([graph.edge_attr.numpy() for graph in train_graphs], axis=0)
    train_edge_labels = np.concatenate([graph.y.numpy() for graph in train_graphs], axis=0).astype(int)
    validation_edges = np.concatenate([graph.edge_attr.numpy() for graph in validation_graphs], axis=0)
    validation_edge_labels = np.concatenate([graph.y.numpy() for graph in validation_graphs], axis=0).astype(int)
    test_edges = np.concatenate([graph.edge_attr.numpy() for graph in test_graphs], axis=0)
    test_edge_labels = np.concatenate([graph.y.numpy() for graph in test_graphs], axis=0).astype(int)
    test_groups = np.concatenate([
        np.repeat(record.capture_id, len(record.labels)) for record in test_records
    ])
    baseline = LogisticRegression(class_weight="balanced", max_iter=2000, random_state=42, solver="liblinear")
    baseline.fit(train_edges, train_edge_labels)
    baseline_val_probs = baseline.predict_proba(validation_edges)[:, 1]
    baseline_threshold = select_threshold(validation_edge_labels, baseline_val_probs, max_fpr=0.05)
    baseline_test_probs = baseline.predict_proba(test_edges)[:, 1]
    baseline_predictions = baseline_test_probs >= baseline_threshold
    from sklearn.metrics import average_precision_score

    baseline_artifact = {
        "model": "balanced-logistic-regression-flow-features-v1",
        "feature_names": ["log_total_bytes", "log_total_packets", "log_duration_ms", "log_packets_per_second", "log_directional_byte_ratio"],
        "edge_scaler": {"mean": edge_scaler.mean_.tolist(), "scale": edge_scaler.scale_.tolist()},
        "coefficients": baseline.coef_.tolist(),
        "intercept": baseline.intercept_.tolist(),
        "validation_threshold": baseline_threshold,
        "threshold_rule": "max validation recall subject to validation FPR <= 0.05",
    }
    baseline_artifact_path = OUTPUT / "edge-logistic-baseline.json"
    baseline_artifact_path.write_text(
        json.dumps(baseline_artifact, indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )
    baseline_artifact["artifact_sha256"] = hashlib.sha256(baseline_artifact_path.read_bytes()).hexdigest()
    baseline_result = {
        "artifact": baseline_artifact_path.name,
        "artifact_sha256": baseline_artifact["artifact_sha256"],
        "validation_threshold": baseline_threshold,
        "test_average_precision": float(average_precision_score(test_edge_labels, baseline_test_probs)),
        "test_metrics": metrics(test_edge_labels, baseline_predictions),
        "test_group_bootstrap_95": _bootstrap_group_intervals(test_edge_labels, baseline_predictions, test_groups),
        "coefficients": baseline.coef_.tolist(),
        "intercept": baseline.intercept_.tolist(),
    }

    config = {
        "epochs": 15,
        "early_stopping_patience": 4,
        "batch_size": 4,
        "hidden_dim": 32,
        "dropout": 0.2,
        "learning_rate": 0.001,
        "weight_decay": 0.0001,
        "seeds": list(SEEDS),
        "threshold_selection": "max validation recall subject to validation FPR <= 0.05",
    }
    seed_results = [
        _train_one_seed(
            train_graphs, validation_graphs, test_graphs,
            seed=seed, args=config, output_dir=OUTPUT,
            scaler_metadata={
                "node_mean": node_scaler.mean_.tolist(), "node_scale": node_scaler.scale_.tolist(),
                "edge_mean": edge_scaler.mean_.tolist(), "edge_scale": edge_scaler.scale_.tolist(),
            },
            dataset_hashes=downloads,
        )
        for seed in SEEDS
    ]
    summary = {
        "experiment_id": "tqh-c2-flow-interaction-graphsage-v1",
        "dataset": {
            "name": "TQH-C2", "version": "1.2.5",
            "doi": "10.5281/zenodo.23905375", "license": "CC BY 4.0",
            "train_validation_profiles": ["A", "B", "C"],
            "held_out_test_profile": "D",
            "train_capture_count": len(train_records),
            "validation_capture_count": len(validation_records),
            "test_capture_count": len(test_records),
            "warmup_fraction_per_capture": 0.2,
            "train_context_flow_count": int(sum(graph.context_flow_count for graph in train_records)),
            "validation_context_flow_count": int(sum(graph.context_flow_count for graph in validation_records)),
            "test_context_flow_count": int(sum(graph.context_flow_count for graph in test_records)),
            "train_unseen_endpoint_appearances": int(sum(graph.unseen_endpoint_count for graph in train_records)),
            "validation_unseen_endpoint_appearances": int(sum(graph.unseen_endpoint_count for graph in validation_records)),
            "test_unseen_endpoint_appearances": int(sum(graph.unseen_endpoint_count for graph in test_records)),
            "train_flow_count": int(sum(len(graph.labels) for graph in train_records)),
            "validation_flow_count": int(sum(len(graph.labels) for graph in validation_records)),
            "test_flow_count": int(sum(len(graph.labels) for graph in test_records)),
            "label_mapping": {"benign": 0, "benign_external": 0, "malicious_c2": 1, "malicious_recon": "excluded (y encodes C2 only)"},
            "excluded_malicious_recon_rows": {"train": train_recon_excluded, "validation": validation_recon_excluded, "test": test_recon_excluded},
            "download_hashes": downloads,
        },
        "split": {
            "training_capture_ids": [record.capture_id for record in train_records],
            "validation_capture_ids": [record.capture_id for record in validation_records],
            "test_capture_ids": [record.capture_id for record in test_records],
            "group_disjoint": True,
        },
        "graph_protocol": {
            "nodes": "endpoint identities local to one capture; address values not model features",
            "edges": "message-passing adjacency uses only chronological warmup flows; later directed target flows are classified without entering adjacency",
            "node_features": ["log_out_flows", "log_in_flows", "log_out_bytes", "log_in_bytes", "log_unique_peers", "log_unique_ports", "log_mean_duration", "log_mean_packets_per_second"],
            "edge_features": ["log_total_bytes", "log_total_packets", "log_duration_ms", "log_packets_per_second", "log_directional_byte_ratio"],
            "target": "per-flow benign versus malicious C2; malicious reconnaissance rows are excluded because the published binary y column encodes C2 only",
            "causal_context": "first 20% of each capture (timestamp order) builds endpoint aggregates and message-passing adjacency; only later 80% flows are prediction targets; target/future flows do not contribute to node features",
        },
        "baseline": baseline_result,
        "graphsage_seeds": seed_results,
        "limitations": [
            "Controlled testbed transport/profile holdout, not enterprise network traffic.",
            "Testbed D shares the Merlin C2 family with Testbed B; this is a cross-profile test, not a fully independent adversary.",
            "Each capture uses a fixed 20% chronological warmup; this is a bounded offline replay, not a continuous live stream or enterprise capacity test.",
            "Malicious reconnaissance rows are excluded from the C2 binary task because the published y field encodes C2 specifically; reconnaissance is not counted as benign or malicious C2.",
            "No raw IP addresses, ports, UIDs or payloads are saved in artifacts.",
        ],
    }
    report_path = OUTPUT / "tqh-c2-graphsage-report.json"
    report_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    prediction_path = OUTPUT / "tqh-c2-graphsage-predictions.csv"
    prediction_fields = [
        "capture_id", "sample_index", "label", "baseline_probability",
        *[f"graphsage_seed_{seed}_probability" for seed in SEEDS],
    ]
    with prediction_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=prediction_fields)
        writer.writeheader()
        cursor = 0
        for record in test_records:
            for index, label in enumerate(record.labels):
                row = {
                    "capture_id": record.capture_id,
                    "sample_index": index,
                    "label": int(label),
                    "baseline_probability": float(baseline_test_probs[cursor]),
                }
                for seed_result in seed_results:
                    row[f"graphsage_seed_{seed_result['seed']}_probability"] = float(
                        seed_result["test_predictions"][cursor]
                    )
                writer.writerow(row)
                cursor += 1
    summary["report_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    print(json.dumps(summary, indent=2, sort_keys=True))
    return summary


if __name__ == "__main__":
    run()
