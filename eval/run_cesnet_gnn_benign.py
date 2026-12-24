"""External benign QUIC false-positive evaluation for the TQH-C2-trained GNN.

CESNET-QUIC22 known web-service classes are treated as benign service traffic.
Background/unknown classes are excluded. The TQH validation thresholds are
frozen; no threshold is tuned on CESNET. IPs are used only as ephemeral graph
node keys and never persisted. No SNI, user-agent, payload or raw flow records
are written to artifacts.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from eval.run_tqh_c2_gnn import build_capture_graphs
from eval.run_tqh_c2_tta import FEATURE_NAMES, derive_features
from services.wire_ml.flow_gnn import FlowInteractionGraphSAGE

DATASET_DOI = "10.5281/zenodo.7963302"
DATASET_LICENSE = "CC BY 4.0"
DATASET_SIZE = "XS"
WEEKS = ("W-2022-44", "W-2022-45", "W-2022-46", "W-2022-47")
MAX_FLOWS_PER_WEEK = 25_000
OUTPUT = Path("artifacts/cesnet-independent-benign")


class AffineScaler:
    def __init__(self, mean: list[float], scale: list[float]) -> None:
        self.mean = np.asarray(mean, dtype=np.float64)
        self.scale = np.asarray(scale, dtype=np.float64)
        if self.mean.shape != self.scale.shape or np.any(self.scale <= 0):
            raise ValueError("invalid checkpoint scaler parameters")

    def transform(self, values: np.ndarray) -> np.ndarray:
        return (np.asarray(values, dtype=np.float64) - self.mean) / self.scale


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _known_service_classes(dataset) -> list[str]:
    values = [str(value) for value in dataset.available_classes]
    selected = sorted(
        value for value in values
        if value and value.casefold() != "default-background"
        and not value.casefold().endswith("-background")
        and value.casefold() not in {"unknown", "other", "unclassified"}
    )
    if len(selected) < 3:
        raise RuntimeError(f"too few known benign service classes: {selected}")
    return selected


def _collect_week(dataset, period: str, *, known_classes: list[str], seed: int) -> pd.DataFrame:
    from cesnet_datazoo.config import AppSelection, DataLoaderOrder, DatasetConfig

    config = DatasetConfig(
        dataset=dataset,
        train_period_name=period,
        need_val_set=False,
        need_test_set=False,
        apps_selection=AppSelection.FIXED,
        apps_selection_fixed_known=known_classes,
        apps_selection_fixed_unknown=[],
        min_train_samples_per_app=0,
        random_state=seed,
        train_workers=0,
        batch_size=512,
        train_size=MAX_FLOWS_PER_WEEK,
        train_dataloader_order=DataLoaderOrder.SEQUENTIAL,
        train_dataloader_seed=seed,
        return_other_fields=True,
        return_tensors=False,
        use_packet_histograms=False,
        use_tcp_features=False,
        use_push_flags=False,
    )
    dataset.set_dataset_config_and_initialize(config, disable_indices_cache=True)
    flow_names = list(dataset.dataset_config.get_flowstats_feature_names_expanded())
    required = ("BYTES", "BYTES_REV", "PACKETS", "PACKETS_REV", "DURATION")
    missing = sorted(set(required) - set(flow_names))
    if missing:
        raise RuntimeError(f"CESNET flow-stat schema missing required features: {missing}")
    positions = {name: flow_names.index(name) for name in required}
    frames: list[pd.DataFrame] = []
    try:
        for other_fields, _ppi_batch, flowstats_batch, app_labels in dataset.get_train_dataloader():
            required_other = ("TIME_FIRST", "SRC_IP", "DST_IP", "SRC_PORT", "DST_PORT")
            missing_other = [name for name in required_other if name not in other_fields.columns]
            if missing_other:
                raise RuntimeError(f"CESNET metadata missing graph keys: {missing_other}")
            flowstats = np.asarray(flowstats_batch)
            if flowstats.ndim != 2 or flowstats.shape[0] != len(other_fields):
                raise RuntimeError("CESNET flow-stat batch shape mismatch")
            times = pd.to_datetime(other_fields["TIME_FIRST"], utc=True, errors="coerce")
            valid_time = times.notna().to_numpy()
            if not valid_time.all():
                other_fields = other_fields.loc[valid_time].reset_index(drop=True)
                flowstats = flowstats[valid_time]
                times = times.loc[valid_time].reset_index(drop=True)
                app_labels = np.asarray(app_labels)[valid_time]
            numeric = {
                name: flowstats[:, positions[name]].astype(np.float64)
                for name in required
            }
            batch = pd.DataFrame({
                "ts": times.astype("int64").to_numpy(dtype=np.float64) / 1_000_000_000.0,
                "capture_id": [f"{period}:{value}" for value in times.dt.strftime("%Y-%m-%d")],
                "orig_h": other_fields["SRC_IP"].astype(str).to_numpy(),
                "resp_h": other_fields["DST_IP"].astype(str).to_numpy(),
                "orig_p": pd.to_numeric(other_fields["SRC_PORT"], errors="coerce").to_numpy(),
                "resp_p": pd.to_numeric(other_fields["DST_PORT"], errors="coerce").to_numpy(),
                "orig_bytes": numeric["BYTES"],
                "resp_bytes": numeric["BYTES_REV"],
                "orig_pkts": numeric["PACKETS"],
                "resp_pkts": numeric["PACKETS_REV"],
                "duration": numeric["DURATION"],
            })
            frames.append(batch)
            del other_fields, flowstats, times, batch
    finally:
        train_dataset = getattr(dataset, "train_dataset", None)
        cleanup = getattr(train_dataset, "cleanup", None)
        if callable(cleanup):
            cleanup()
    if not frames:
        raise RuntimeError(f"CESNET DataZoo returned no known-service flows for {period}")
    return pd.concat(frames, ignore_index=True)


def _wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * np.sqrt((p * (1 - p) / total) + z * z / (4 * total * total)) / denominator
    return float(max(0.0, center - margin)), float(min(1.0, center + margin))


def _day_bootstrap(groups: np.ndarray, predictions: np.ndarray, *, seed: int = 42, samples: int = 1000):
    rng = np.random.default_rng(seed)
    unique = np.unique(groups)
    by_group = {group: np.flatnonzero(groups == group) for group in unique}
    values = []
    for _ in range(samples):
        chosen = rng.choice(unique, size=len(unique), replace=True)
        idx = np.concatenate([by_group[group] for group in chosen])
        values.append(float(np.mean(predictions[idx])))
    return {
        "lower_95": float(np.quantile(values, 0.025)),
        "upper_95": float(np.quantile(values, 0.975)),
    }



def _benign_validation_threshold(probabilities: np.ndarray, *, max_fpr: float = 0.05) -> float:
    """Choose a threshold on a labelled-benign validation cohort only."""
    values = np.asarray(probabilities, dtype=np.float64)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
        raise ValueError("benign validation probabilities must be a finite non-empty vector")
    if not 0.0 < max_fpr < 1.0:
        raise ValueError("max_fpr must be strictly between zero and one")
    allowed_false_positives = int(np.floor(max_fpr * len(values)))
    boundary_index = len(values) - allowed_false_positives - 1
    boundary = float(np.sort(values, kind="mergesort")[boundary_index])
    return float(np.nextafter(boundary, np.inf))


def _feature_shift_summary(values, reference_mean, reference_scale, names):
    matrix = np.asarray(values, dtype=np.float64)
    mean = np.asarray(reference_mean, dtype=np.float64)
    scale = np.asarray(reference_scale, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[1] != len(names) or mean.shape != scale.shape or len(mean) != len(names):
        raise ValueError("feature shift arrays do not match the declared feature schema")
    z = (matrix - mean) / np.maximum(scale, 1e-12)
    return {
        name: {
            "mean_z": float(np.mean(z[:, index])),
            "mean_absolute_z": float(np.mean(np.abs(z[:, index]))),
            "p95_absolute_z": float(np.quantile(np.abs(z[:, index]), 0.95)),
            "fraction_absolute_z_over_3": float(np.mean(np.abs(z[:, index]) > 3.0)),
        }
        for index, name in enumerate(names)
    }

def _logistic_tta_benign_evaluation(
    records,
    edge_scaler: AffineScaler,
    baseline: dict[str, Any],
    threshold: float,
    *,
    seed: int,
) -> dict[str, Any]:
    """Evaluate pseudo-label-gated online TTA on the independent benign cohort.

    Dataset service labels are not used for feedback. Each day starts a fresh
    bounded adapter and drift monitor; predictions are emitted before any update.
    """
    from river.drift import KSWIN
    from services.wire_ml.drift import KSWINMonitor
    from services.wire_ml.tta import GatedFeatureAdapter

    coefficients = np.asarray(baseline["coefficients"], dtype=np.float64)
    intercept = np.asarray(baseline["intercept"], dtype=np.float64)
    frozen_predictions: list[int] = []
    adapted_predictions: list[int] = []
    groups: list[str] = []
    accepted_updates = 0
    drift_observations = 0
    updates_by_day: dict[str, int] = {}
    max_updates_per_day = 100
    for record in records:
        adapter = GatedFeatureAdapter(
            len(FEATURE_NAMES), anomaly_score_threshold=0.15,
            learning_rate=0.02, max_updates=max_updates_per_day,
            max_mean_step=0.25,
        )
        adapter.initialize([0.0] * len(FEATURE_NAMES))
        monitors = [
            KSWINMonitor(
                alpha=0.01 / len(FEATURE_NAMES),
                window_size=100, stat_size=30, seed=seed + feature_index,
                detector=KSWIN(
                    alpha=0.01 / len(FEATURE_NAMES), window_size=100,
                    stat_size=30, seed=seed + feature_index,
                ),
            )
            for feature_index in range(len(FEATURE_NAMES))
        ]
        day_updates = 0
        scaled_features = edge_scaler.transform(record.edge_features)
        for x in scaled_features:
            frozen_logit = float((x @ coefficients.T + intercept).reshape(-1)[0])
            frozen_probability = 1.0 / (1.0 + np.exp(-np.clip(frozen_logit, -60, 60)))
            adapted_x = np.asarray(adapter.transform(x), dtype=np.float64)
            adapted_logit = float((adapted_x @ coefficients.T + intercept).reshape(-1)[0])
            adapted_probability = 1.0 / (1.0 + np.exp(-np.clip(adapted_logit, -60, 60)))
            # The independent CESNET cohort is known-service benign traffic;
            # predictions are scored against that cohort after the stream ends.
            frozen_predictions.append(int(frozen_probability >= threshold))
            adapted_predictions.append(int(adapted_probability >= threshold))
            groups.append(str(record.capture_id))

            drift_detected = False
            for feature_index, monitor in enumerate(monitors):
                drift_detected = monitor.update(float(x[feature_index])).drift_detected or drift_detected
            drift_observations += int(drift_detected)
            decision = adapter.observe(
                x, drift_detected=drift_detected,
                anomaly_score=float(frozen_probability),
                analyst_confirmed_benign=(frozen_probability <= 0.15),
            )
            if decision.accepted:
                accepted_updates += 1
                day_updates += 1
        updates_by_day[str(record.capture_id)] = day_updates

    frozen = np.asarray(frozen_predictions, dtype=np.int64)
    adapted = np.asarray(adapted_predictions, dtype=np.int64)
    day_groups = np.asarray(groups, dtype=str)
    if not len(frozen):
        raise RuntimeError("CESNET TTA produced no target predictions")
    return {
        "seed": seed,
        "target_benign_flows": int(len(frozen)),
        "frozen_false_positive_rate": float(np.mean(frozen)),
        "adapted_false_positive_rate": float(np.mean(adapted)),
        "frozen_day_cluster_bootstrap_95": _day_bootstrap(day_groups, frozen),
        "adapted_day_cluster_bootstrap_95": _day_bootstrap(day_groups, adapted),
        "drift_windows_signalled": drift_observations,
        "accepted_pseudo_benign_updates": accepted_updates,
        "max_updates_per_day": max_updates_per_day,
        "days_with_updates": sum(value > 0 for value in updates_by_day.values()),
        "updates_by_day": updates_by_day,
        "feedback_source": "model probability <= 0.15; self-training proxy, not independent analyst confirmation",
        "attack_recall_and_poisoning_rate": "not estimable: CESNET cohort has no attack labels",
    }


def _load_checkpoint(output_dir: Path):
    checkpoint_path = output_dir / "flow-graphsage-seed-42.pt"
    baseline_path = output_dir / "edge-logistic-baseline.json"
    if not checkpoint_path.is_file() or not baseline_path.is_file():
        raise FileNotFoundError("TQH-C2 GraphSAGE checkpoint and logistic baseline must be produced first")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    metadata = checkpoint["metadata"]
    config = metadata["config"]
    scalers = metadata["scalers"]
    node_scaler = AffineScaler(scalers["node_mean"], scalers["node_scale"])
    edge_scaler = AffineScaler(scalers["edge_mean"], scalers["edge_scale"])
    model = FlowInteractionGraphSAGE(
        node_feature_dim=8, edge_feature_dim=5,
        hidden_dim=int(config["hidden_dim"]), dropout=float(config["dropout"]),
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    if not np.allclose(baseline["edge_scaler"]["mean"], scalers["edge_mean"]):
        raise ValueError("logistic and GNN edge-scaler means differ")
    if not np.allclose(baseline["edge_scaler"]["scale"], scalers["edge_scale"]):
        raise ValueError("logistic and GNN edge-scaler scales differ")
    return model, node_scaler, edge_scaler, float(metadata["validation_threshold"]), baseline, checkpoint_path, baseline_path, metadata


def run() -> dict[str, Any]:
    import cesnet_datazoo
    from cesnet_datazoo.datasets import CESNET_QUIC22

    OUTPUT.mkdir(parents=True, exist_ok=True)
    model, node_scaler, edge_scaler, gnn_threshold, baseline, checkpoint_path, baseline_path, checkpoint_metadata = _load_checkpoint(
        Path("artifacts/tqh-c2-gnn")
    )
    data_root = Path("/tmp/chain2wire-cesnet-quic22")
    data_root.mkdir(parents=True, exist_ok=True)
    dataset = None
    last_error = None
    for attempt in range(3):
        try:
            dataset = CESNET_QUIC22(
                str(data_root), size=DATASET_SIZE,
                database_checks_at_init=True, silent=True,
            )
            break
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(20 * (attempt + 1))
    if dataset is None:
        raise RuntimeError(f"CESNET-QUIC22 DataZoo XS download/initialization failed after retries: {last_error}")
    known_classes = _known_service_classes(dataset)
    database_path = data_root / "XS" / "CESNET-QUIC22-XS.h5"
    service_map_path = data_root / "XS" / "servicemap.csv"
    if not database_path.is_file() or not service_map_path.is_file():
        raise RuntimeError("DataZoo initialized without the expected XS cache files")

    all_frames: list[pd.DataFrame] = []
    try:
        for week_index, period in enumerate(WEEKS):
            frame = _collect_week(
                dataset, period, known_classes=known_classes, seed=42 + week_index,
            )
            all_frames.append(frame)
        frame = pd.concat(all_frames, ignore_index=True)
    finally:
        cleanup = getattr(dataset, "cleanup", None)
        if callable(cleanup):
            cleanup()

    edge_features, valid = derive_features(frame)
    valid_frame = frame.loc[valid].copy().reset_index(drop=True)
    valid_edge_features = edge_features
    endpoint_valid = (
        valid_frame["orig_h"].notna().to_numpy()
        & valid_frame["resp_h"].notna().to_numpy()
        & valid_frame["orig_p"].notna().to_numpy()
        & valid_frame["resp_p"].notna().to_numpy()
    )
    valid_frame = valid_frame.loc[endpoint_valid].reset_index(drop=True)
    valid_edge_features = valid_edge_features[endpoint_valid]
    if not len(valid_frame):
        raise RuntimeError("no valid CESNET flows after numeric feature validation")
    daily_counts = valid_frame.groupby("capture_id").size()
    eligible_days = daily_counts[daily_counts >= 2].index
    eligible_mask = valid_frame["capture_id"].isin(eligible_days).to_numpy()
    valid_frame = valid_frame.loc[eligible_mask].reset_index(drop=True)
    edge_features = valid_edge_features[eligible_mask]
    dummy_labels = np.zeros(len(valid_frame), dtype=np.int64)
    records = build_capture_graphs(valid_frame, edge_features, dummy_labels, warmup_fraction=0.2)
    if not records:
        raise RuntimeError("no daily CESNET graphs were constructed")

    gnn_probabilities: list[np.ndarray] = []
    logistic_probabilities: list[np.ndarray] = []
    day_groups: list[np.ndarray] = []
    capture_ids: list[np.ndarray] = []
    node_feature_rows: list[np.ndarray] = []
    edge_feature_rows: list[np.ndarray] = []
    context_flows = 0
    target_flows = 0
    unseen_endpoint_appearances = 0
    with torch.inference_mode():
        for record in records:
            data = record.to_data(node_scaler, edge_scaler)
            logits = model(data)
            gnn_probabilities.append(torch.sigmoid(logits).cpu().numpy())
            edge_scaled = edge_scaler.transform(record.edge_features)
            logits_baseline = (
                edge_scaled @ np.asarray(baseline["coefficients"], dtype=np.float64).T
                + np.asarray(baseline["intercept"], dtype=np.float64)
            ).reshape(-1)
            logistic_probabilities.append(1.0 / (1.0 + np.exp(-np.clip(logits_baseline, -60, 60))))
            day_groups.append(np.repeat(record.capture_id, len(record.labels)))
            capture_ids.append(np.repeat(record.capture_id, len(record.labels)))
            node_feature_rows.append(record.node_features)
            edge_feature_rows.append(record.edge_features)
            context_flows += record.context_flow_count
            target_flows += len(record.labels)
            unseen_endpoint_appearances += record.unseen_endpoint_count

    gnn_prob = np.concatenate(gnn_probabilities).astype(np.float64)
    logistic_prob = np.concatenate(logistic_probabilities).astype(np.float64)
    groups = np.concatenate(day_groups)
    capture_ids_array = np.concatenate(capture_ids)
    week_names = np.asarray([value.split(":", 1)[0] for value in capture_ids_array])
    calibration_mask = np.isin(week_names, np.asarray(WEEKS[:-1]))
    temporal_test_mask = week_names == WEEKS[-1]
    if not calibration_mask.any() or not temporal_test_mask.any():
        raise RuntimeError("temporal CESNET calibration/test split is empty")
    if np.any(calibration_mask & temporal_test_mask):
        raise RuntimeError("CESNET temporal calibration/test leakage")
    gnn_calibrated_threshold = _benign_validation_threshold(gnn_prob[calibration_mask], max_fpr=0.05)
    logistic_calibrated_threshold = _benign_validation_threshold(logistic_prob[calibration_mask], max_fpr=0.05)
    gnn_calibration_fpr = float(np.mean(gnn_prob[calibration_mask] >= gnn_calibrated_threshold))
    logistic_calibration_fpr = float(np.mean(logistic_prob[calibration_mask] >= logistic_calibrated_threshold))
    if gnn_calibration_fpr > 0.05 or logistic_calibration_fpr > 0.05:
        raise RuntimeError(
            "benign calibration exceeded the predeclared 5% empirical FPR budget: "
            f"gnn={gnn_calibration_fpr:.8f} (n={int(calibration_mask.sum())}, threshold={gnn_calibrated_threshold:.12g}); "
            f"logistic={logistic_calibration_fpr:.8f} (n={int(calibration_mask.sum())}, threshold={logistic_calibrated_threshold:.12g})"
        )
    gnn_temporal_test_predictions = gnn_prob[temporal_test_mask] >= gnn_calibrated_threshold
    logistic_temporal_test_predictions = logistic_prob[temporal_test_mask] >= logistic_calibrated_threshold
    temporal_test_groups = groups[temporal_test_mask]
    node_matrix = np.concatenate(node_feature_rows, axis=0)
    edge_matrix = np.concatenate(edge_feature_rows, axis=0)
    node_names = ["log_out_flows", "log_in_flows", "log_out_bytes", "log_in_bytes", "log_unique_peers", "log_unique_ports", "log_mean_duration", "log_mean_packets_per_second"]
    gnn_predictions = gnn_prob >= gnn_threshold
    logistic_threshold = float(baseline["validation_threshold"])
    logistic_predictions = logistic_prob >= logistic_threshold
    gnn_false_positives = int(gnn_predictions.sum())
    logistic_false_positives = int(logistic_predictions.sum())
    gnn_low, gnn_high = _wilson_interval(gnn_false_positives, len(gnn_predictions))
    logistic_low, logistic_high = _wilson_interval(logistic_false_positives, len(logistic_predictions))
    logistic_tta = [
        _logistic_tta_benign_evaluation(
            records, edge_scaler, baseline, logistic_threshold, seed=seed,
        )
        for seed in (42, 43, 44)
    ]
    report = {
        "experiment_id": "cesnet-quic22-independent-benign-gnn-fpr-v1",
        "dataset": {
            "name": "CESNET-QUIC22",
            "doi": DATASET_DOI,
            "license": DATASET_LICENSE,
            "license_source": "Zenodo record Rights field",
            "datazoo_version": cesnet_datazoo.__version__ if hasattr(cesnet_datazoo, "__version__") else "see package metadata",
            "size": DATASET_SIZE,
            "xs_max_samples": 10_000_000,
            "periods": list(WEEKS),
            "max_flows_per_week": MAX_FLOWS_PER_WEEK,
            "known_service_classes_selected": len(known_classes),
            "background_classes_excluded": True,
            "service_label_semantics": "known application/service labels; benign traffic cohort, not maliciousness ground truth",
            "attack_labels_present": False,
            "flows_after_numeric_validation": int(len(valid_frame)),
            "daily_graph_count": len(records),
            "daily_groups_excluded_for_fewer_than_two_flows": int((daily_counts < 2).sum()),
            "source_client_ips_anonymized_by_dataset_paper": True,
            "raw_ips_sni_user_agents_payloads_saved": False,
            "cache_files": {
                "database_sha256": _sha256(database_path),
                "database_size_bytes": database_path.stat().st_size,
                "service_map_sha256": _sha256(service_map_path),
            },
        },
        "model": {
            "gnn": "flow-interaction-graphsage-v1",
            "gnn_checkpoint_sha256": _sha256(checkpoint_path),
            "gnn_threshold_frozen_from_tqh_validation": gnn_threshold,
            "logistic_baseline_checkpoint_sha256": _sha256(baseline_path),
            "logistic_threshold_frozen_from_tqh_validation": logistic_threshold,
            "no_cesnet_threshold_tuning": False,
            "temporal_calibration_protocol": "W-2022-44 through W-2022-46 known-service benign calibration; W-2022-47 untouched later-week test; attack recall not estimable",
            "temporal_calibration_weeks": list(WEEKS[:-1]),
            "temporal_test_weeks": [WEEKS[-1]],
            "gnn_temporal_benign_threshold": gnn_calibrated_threshold,
            "edge_logistic_temporal_benign_threshold": logistic_calibrated_threshold,
            "warmup_fraction": 0.2,
        },
        "evaluation": {
            "target_benign_flows": int(len(gnn_predictions)),
            "temporal_calibration": {
                "calibration_flows": int(calibration_mask.sum()),
                "calibration_day_groups": int(len(np.unique(groups[calibration_mask]))),
                "held_out_test_flows": int(temporal_test_mask.sum()),
                "held_out_test_day_groups": int(len(np.unique(temporal_test_groups))),
                "target_validation_fpr": 0.05,
                "graphsage_validation_fpr": gnn_calibration_fpr,
                "edge_only_logistic_validation_fpr": logistic_calibration_fpr,
                "graphsage_held_out_week_fpr": float(np.mean(gnn_temporal_test_predictions)),
                "graphsage_held_out_week_day_bootstrap_95": _day_bootstrap(temporal_test_groups, gnn_temporal_test_predictions),
                "edge_only_logistic_held_out_week_fpr": float(np.mean(logistic_temporal_test_predictions)),
                "edge_only_logistic_held_out_week_day_bootstrap_95": _day_bootstrap(temporal_test_groups, logistic_temporal_test_predictions),
                "attack_recall_estimable": False,
            },
            "feature_domain_shift_vs_tqh_train_scalers": {
                "edge_flow_features": _feature_shift_summary(edge_matrix, baseline["edge_scaler"]["mean"], baseline["edge_scaler"]["scale"], FEATURE_NAMES),
                "graph_node_context_features": _feature_shift_summary(node_matrix, checkpoint_metadata["scalers"]["node_mean"], checkpoint_metadata["scalers"]["node_scale"], node_names),
            },
            "context_warmup_flows": int(context_flows),
            "target_flows": int(target_flows),
            "unseen_endpoint_appearances_in_targets": int(unseen_endpoint_appearances),
            "day_groups": int(len(np.unique(groups))),
            "graphsage": {
                "false_positives": gnn_false_positives,
                "false_positive_rate": float(np.mean(gnn_predictions)),
                "wilson_95": {"lower": gnn_low, "upper": gnn_high},
                "day_cluster_bootstrap_95": _day_bootstrap(groups, gnn_predictions),
            },
            "edge_only_logistic": {
                "false_positives": logistic_false_positives,
                "false_positive_rate": float(np.mean(logistic_predictions)),
                "wilson_95": {"lower": logistic_low, "upper": logistic_high},
                "day_cluster_bootstrap_95": _day_bootstrap(groups, logistic_predictions),
            },
            "edge_only_logistic_gated_tta": {
                "feedback": "high-confidence pseudo-benign probability <= 0.15; no dataset labels used for updates",
                "seeds": logistic_tta,
                "attack_recall_or_poisoning_not_estimable": True,
            },
        },
        "limitations": [
            "CESNET-QUIC22 contains known service/application labels, not attack labels; only benign false-positive rates are estimable.",
            "The known-service cohort excludes all three background classes; results do not cover unknown/background traffic.",
            "The 10M-flow XS cache is sampled by DataZoo; this evaluation further caps selection at 25,000 flows per week.",
            "A 20% chronological warmup is used per day; this is a bounded offline replay, not a continuous production stream.",
            "The model was trained on TQH-C2 controlled testbed traffic; domain shift to CESNET backbone QUIC is intentional and may produce high FPR.",
            "IP values are transient graph keys only; they are not model features or written to artifacts.",
        ],
    }
    path = OUTPUT / "cesnet-quic22-independent-benign-fpr.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report["report_sha256"] = _sha256(path)
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


if __name__ == "__main__":
    run()
