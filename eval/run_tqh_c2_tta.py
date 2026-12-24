"""Cross-profile TTA evaluation on TQH-C2's held-out Merlin/H2-TLS flows.

The training/validation set uses Testbeds A/B/C; Testbed D is held out by
transport profile. Cell captures are processed in timestamp order. Only flow
summary features are used; identifiers, IPs, ports, SNI, and JA4 fingerprints
are not model inputs. Oracle-feedback TTA is explicitly an upper bound.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq
from river.drift import KSWIN
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from eval.preflight_tqh_c2 import FILES, download_verified, safe_zip_members
from services.wire_ml.drift import KSWINMonitor
from services.wire_ml.tta import GatedFeatureAdapter, QuarantinedFeatureAdapter
from services.wire_ml.tta_quarantine import SQLitePseudoLabelQuarantine

FEATURE_NAMES = (
    "log_total_bytes",
    "log_total_packets",
    "log_duration_ms",
    "log_packets_per_second",
    "log_directional_byte_ratio",
)
SOURCE_COLUMNS = (
    "ts", "capture_id", "interval_s", "jitter_pct", "orig_h", "orig_p", "resp_h", "resp_p",
    "orig_bytes", "resp_bytes", "orig_pkts", "resp_pkts",
    "duration", "label_raw", "y",
)
OUTPUT = Path("artifacts/tqh-c2-tta")


def derive_features(frame) -> tuple[np.ndarray, np.ndarray]:
    """Return finite flow-summary features and a row-validity mask."""
    import pandas as pd

    numeric_names = ("orig_bytes", "resp_bytes", "orig_pkts", "resp_pkts", "duration")
    numeric = {
        name: pd.to_numeric(frame[name], errors="coerce").to_numpy(dtype=float)
        for name in numeric_names
    }
    valid = np.ones(len(frame), dtype=bool)
    for values in numeric.values():
        valid &= np.isfinite(values)
    for name in ("orig_bytes", "resp_bytes", "orig_pkts", "resp_pkts", "duration"):
        valid &= numeric[name] >= 0

    orig_bytes = numeric["orig_bytes"][valid]
    resp_bytes = numeric["resp_bytes"][valid]
    total_bytes = orig_bytes + resp_bytes
    total_packets = numeric["orig_pkts"][valid] + numeric["resp_pkts"][valid]
    duration = numeric["duration"][valid]
    safe_packets = np.maximum(total_packets, 1.0)
    safe_duration = np.maximum(duration, 1e-6)
    features = np.column_stack((
        np.log1p(total_bytes),
        np.log1p(total_packets),
        np.log1p(duration * 1000.0),
        np.log1p(total_packets / safe_duration),
        np.log((orig_bytes + 1.0) / (resp_bytes + 1.0)),
    ))
    if not np.isfinite(features).all():
        raise ValueError("derived flow features contain non-finite values")
    return features.astype(np.float64), valid


def binary_eligible_mask(frame) -> np.ndarray:
    """Exclude malicious reconnaissance: published y encodes C2 only."""
    raw = frame["label_raw"].astype(str).str.lower()
    return (raw != "malicious_recon").to_numpy(dtype=bool)


def labels_from_frame(frame) -> np.ndarray:
    mapping = {"benign": 0, "benign_external": 0, "malicious_c2": 1}
    raw = frame["label_raw"].astype(str).str.lower()
    unknown = sorted(set(raw) - set(mapping))
    if unknown:
        raise ValueError(f"unrecognized TQH-C2 labels: {unknown}")
    labels = raw.map(mapping).to_numpy(dtype=np.int64)
    published_y = frame["y"].to_numpy(dtype=np.int64)
    if not np.array_equal(labels, published_y):
        raise ValueError("published y column disagrees with label_raw mapping")
    return labels


def metrics(labels: np.ndarray, predictions: np.ndarray) -> dict[str, Any]:
    labels = np.asarray(labels, dtype=np.int64)
    predictions = np.asarray(predictions, dtype=np.int64)
    tp = int(np.sum((labels == 1) & (predictions == 1)))
    fp = int(np.sum((labels == 0) & (predictions == 1)))
    fn = int(np.sum((labels == 1) & (predictions == 0)))
    tn = int(np.sum((labels == 0) & (predictions == 0)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "n": int(len(labels)), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
        "accuracy": (tp + tn) / len(labels) if len(labels) else 0.0,
    }


def ranking_metrics(labels: np.ndarray, probabilities: np.ndarray) -> dict[str, float]:
    from sklearn.metrics import average_precision_score, roc_auc_score

    labels = np.asarray(labels, dtype=np.int64)
    probabilities = np.asarray(probabilities, dtype=np.float64)
    return {
        "roc_auc": float(roc_auc_score(labels, probabilities)),
        "average_precision": float(average_precision_score(labels, probabilities)),
    }


def select_threshold(labels: np.ndarray, probabilities: np.ndarray, *, max_fpr: float = 0.05) -> float:
    candidates = np.unique(np.concatenate(([0.0, 1.0], probabilities)))
    eligible: list[tuple[float, float, float]] = []
    for threshold in candidates:
        result = metrics(labels, probabilities >= threshold)
        if result["false_positive_rate"] <= max_fpr:
            eligible.append((result["recall"], result["precision"], float(threshold)))
    if not eligible:
        return 1.0
    return max(eligible)[2]


def _read_parquet(path: Path):
    import pandas as pd

    table = pq.read_table(path, columns=list(SOURCE_COLUMNS))
    frame = table.to_pandas()
    frame["capture_id"] = frame["capture_id"].astype(str)
    frame["label_raw"] = frame["label_raw"].astype(str)
    return frame


def _load_archives(root: Path) -> tuple[Any, Any, list[dict[str, Any]]]:
    downloads = [
        download_verified(name, md5, root)
        for name, md5 in FILES.items()
        if name in {"TQH-C2_features_v110.zip", "TQH-C2_features_D.zip"}
    ]
    frames: dict[str, Any] = {}
    for archive_name in ("TQH-C2_features_v110.zip", "TQH-C2_features_D.zip"):
        archive_path = root / archive_name
        with zipfile.ZipFile(archive_path) as archive:
            members = safe_zip_members(archive)
            extracted = root / archive_path.stem
            extracted.mkdir()
            archive.extractall(extracted)
        wanted = (
            "features/testbed_A.parquet",
            "features/testbed_B.parquet",
            "features/testbed_C.parquet",
        ) if archive_name.endswith("v110.zip") else ("features_D/testbed_D.parquet",)
        for relative in wanted:
            path = extracted / relative
            if not path.is_file():
                raise FileNotFoundError(f"required published feature table is missing: {relative}")
            frames[relative] = _read_parquet(path)
    train = __import__("pandas").concat(
        [frames[f"features/testbed_{name}.parquet"] for name in "ABC"],
        ignore_index=True,
    )
    test = frames["features_D/testbed_D.parquet"]
    return train, test, downloads


def _bootstrap_group_intervals(
    labels: np.ndarray,
    predictions: np.ndarray,
    groups: np.ndarray,
    *,
    seed: int = 42,
    samples: int = 500,
) -> dict[str, dict[str, float]]:
    rng = np.random.default_rng(seed)
    unique_groups = np.unique(groups)
    values: dict[str, list[float]] = {"fpr": [], "recall": [], "f1": []}
    indices = {group: np.flatnonzero(groups == group) for group in unique_groups}
    for _ in range(samples):
        sampled = rng.choice(unique_groups, size=len(unique_groups), replace=True)
        selected = np.concatenate([indices[group] for group in sampled])
        result = metrics(labels[selected], predictions[selected])
        values["fpr"].append(result["false_positive_rate"])
        values["recall"].append(result["recall"])
        values["f1"].append(result["f1"])
    return {
        key: {
            "lower_95": float(np.quantile(items, 0.025)),
            "upper_95": float(np.quantile(items, 0.975)),
        }
        for key, items in values.items()
    }


def temporal_drift_diagnostic(
    frame,
    labels: np.ndarray,
    drift_flags: np.ndarray,
) -> dict[str, Any]:
    """Measure retrospective KSWIN timing relative to labelled C2 onset.

    This is a temporal distribution-shift diagnostic, not an attack classifier:
    labels are consulted only after replay to calculate delay and are never fed
    into the drift monitors or pseudo-label update gate.
    """
    labels = np.asarray(labels, dtype=np.int64)
    drift_flags = np.asarray(drift_flags, dtype=bool)
    if len(frame) != len(labels) or len(labels) != len(drift_flags):
        raise ValueError("temporal drift diagnostic inputs must have equal lengths")
    timestamps = frame["ts"].to_numpy(dtype=np.float64)
    if not np.isfinite(timestamps).all():
        raise ValueError("temporal drift diagnostic timestamps must be finite")

    attack_captures = 0
    post_onset_signalled = 0
    pre_onset_signalled = 0
    no_post_onset_signal = 0
    benign_captures = 0
    benign_with_drift = 0
    delays_seconds: list[float] = []

    for _capture_id, index_values in frame.groupby("capture_id", sort=True).indices.items():
        positions = np.asarray(index_values, dtype=np.int64)
        attack_positions = positions[labels[positions] == 1]
        capture_drift = positions[drift_flags[positions]]
        if len(attack_positions) == 0:
            benign_captures += 1
            benign_with_drift += int(len(capture_drift) > 0)
            continue

        attack_captures += 1
        onset = int(attack_positions[0])
        before = capture_drift[capture_drift < onset]
        after = capture_drift[capture_drift >= onset]
        pre_onset_signalled += int(len(before) > 0)
        if len(after) == 0:
            no_post_onset_signal += 1
            continue
        post_onset_signalled += 1
        first_signal = int(after[0])
        delays_seconds.append(max(0.0, float(timestamps[first_signal] - timestamps[onset])))

    return {
        "interpretation": (
            "retrospective KSWIN feature-distribution signal timing after the first "
            "labelled C2 flow in each capture; not a classifier alert or causal detection delay"
        ),
        "attack_captures": attack_captures,
        "attack_captures_with_post_onset_drift_signal": post_onset_signalled,
        "attack_captures_without_post_onset_drift_signal": no_post_onset_signal,
        "attack_captures_with_pre_onset_drift_signal": pre_onset_signalled,
        "median_post_onset_signal_delay_seconds": (
            float(np.median(delays_seconds)) if delays_seconds else None
        ),
        "p95_post_onset_signal_delay_seconds": (
            float(np.quantile(delays_seconds, 0.95)) if delays_seconds else None
        ),
        "benign_captures": benign_captures,
        "benign_captures_with_any_drift_signal": benign_with_drift,
    }



def causal_classifier_alert_delay(frame, labels: np.ndarray, predictions: np.ndarray) -> dict[str, Any]:
    """Score causal per-flow alerts; labels define onset only after replay."""
    labels = np.asarray(labels, dtype=np.int64)
    predictions = np.asarray(predictions, dtype=bool)
    if len(frame) != len(labels) or len(labels) != len(predictions):
        raise ValueError("causal alert delay inputs must have equal lengths")
    timestamps = frame["ts"].to_numpy(dtype=np.float64)
    if not np.isfinite(timestamps).all():
        raise ValueError("causal alert delay timestamps must be finite")
    attack_groups = detected = undetected = pre_onset = 0
    delays: list[float] = []
    for _, values in frame.groupby("capture_id", sort=True).indices.items():
        indexes = np.asarray(values, dtype=np.int64)
        attack_indexes = indexes[labels[indexes] == 1]
        if not len(attack_indexes):
            continue
        attack_groups += 1
        onset = int(attack_indexes[0])
        pre_onset += int(np.any(predictions[indexes[indexes < onset]]))
        alerts = indexes[(indexes >= onset) & predictions[indexes]]
        if not len(alerts):
            undetected += 1
        else:
            detected += 1
            delays.append(max(0.0, float(timestamps[int(alerts[0])] - timestamps[onset])))
    return {
        "attack_captures": attack_groups,
        "captures_with_post_onset_classifier_alert": detected,
        "captures_without_post_onset_classifier_alert": undetected,
        "captures_with_pre_onset_classifier_alert": pre_onset,
        "median_post_onset_alert_delay_seconds": float(np.median(delays)) if delays else None,
        "p95_post_onset_alert_delay_seconds": float(np.quantile(delays, 0.95)) if delays else None,
        "interpretation": "causal timestamp-order replay; labels are used only after prediction to define onset",
    }


def _evaluate_stream(
    test_frame, test_scaled, test_y, model, threshold, *,
    quarantine_root: Path, seed: int,
):
    values = {
        key: [] for key in (
            "baseline_predictions", "oracle_predictions", "pseudo_predictions",
            "quarantine_predictions", "baseline_probabilities", "oracle_probabilities",
            "pseudo_probabilities", "quarantine_probabilities", "groups", "drift_flags",
        )
    }
    counts = {
        "drift_observations": 0,
        "accepted_oracle": 0,
        "accepted_pseudo": 0,
        "accepted_oracle_attack": 0,
        "accepted_pseudo_attack": 0,
        "staged_quarantine": 0,
        "pending_quarantine": 0,
        "accepted_quarantine": 0,
        "accepted_quarantine_attack": 0,
        "quarantine_capacity_rejections": 0,
    }
    quarantine_root.mkdir(parents=True, exist_ok=True)
    for capture_id, indexes in test_frame.groupby("capture_id", sort=True).indices.items():
        positions = np.asarray(indexes, dtype=np.int64)
        oracle = GatedFeatureAdapter(
            len(FEATURE_NAMES), anomaly_score_threshold=0.15,
            learning_rate=0.02, max_updates=100, max_mean_step=0.25,
        )
        pseudo = GatedFeatureAdapter(
            len(FEATURE_NAMES), anomaly_score_threshold=0.15,
            learning_rate=0.02, max_updates=100, max_mean_step=0.25,
        )
        quarantined = GatedFeatureAdapter(
            len(FEATURE_NAMES), anomaly_score_threshold=0.15,
            learning_rate=0.02, max_updates=100, max_mean_step=0.25,
        )
        oracle.initialize([0.0] * len(FEATURE_NAMES))
        pseudo.initialize([0.0] * len(FEATURE_NAMES))
        quarantined.initialize([0.0] * len(FEATURE_NAMES))
        capture_hash = hashlib.sha256(str(capture_id).encode()).hexdigest()[:16]
        oracle_ledger = SQLitePseudoLabelQuarantine(
            quarantine_root / f"oracle-{seed}-{capture_hash}.sqlite3",
            feature_count=len(FEATURE_NAMES),
            max_pending=256,
        )
        quarantine_ledger = SQLitePseudoLabelQuarantine(
            quarantine_root / f"review-required-{seed}-{capture_hash}.sqlite3",
            feature_count=len(FEATURE_NAMES),
            max_pending=256,
        )
        oracle_gate = QuarantinedFeatureAdapter(oracle, oracle_ledger)
        quarantine_gate = QuarantinedFeatureAdapter(quarantined, quarantine_ledger)
        monitors = [
            KSWINMonitor(
                alpha=0.01 / len(FEATURE_NAMES), window_size=100, stat_size=30,
                seed=seed + i,
                detector=KSWIN(
                    alpha=0.01 / len(FEATURE_NAMES), window_size=100,
                    stat_size=30, seed=seed + i,
                ),
            )
            for i in range(len(FEATURE_NAMES))
        ]
        for position in positions:
            x = test_scaled[position]
            y = int(test_y[position])
            baseline_p = float(model.predict_proba(x.reshape(1, -1))[0, 1])
            drift = False
            for i, monitor in enumerate(monitors):
                drift = monitor.update(float(x[i])).drift_detected or drift
            counts["drift_observations"] += int(drift)

            ox = np.asarray(oracle.transform(x), dtype=np.float64)
            px = np.asarray(pseudo.transform(x), dtype=np.float64)
            qx = np.asarray(quarantine_gate.adapter.transform(x), dtype=np.float64)
            oracle_p = float(model.predict_proba(ox.reshape(1, -1))[0, 1])
            pseudo_p = float(model.predict_proba(px.reshape(1, -1))[0, 1])
            quarantine_p = float(model.predict_proba(qx.reshape(1, -1))[0, 1])
            for key, value in (
                ("baseline_probabilities", baseline_p),
                ("oracle_probabilities", oracle_p),
                ("pseudo_probabilities", pseudo_p),
                ("quarantine_probabilities", quarantine_p),
                ("baseline_predictions", int(baseline_p >= threshold)),
                ("oracle_predictions", int(oracle_p >= threshold)),
                ("pseudo_predictions", int(pseudo_p >= threshold)),
                ("quarantine_predictions", int(quarantine_p >= threshold)),
                ("groups", str(capture_id)),
                ("drift_flags", drift),
            ):
                values[key].append(value)

            source_event_id = f"{capture_id}:{int(position)}"
            oracle_candidate = oracle_gate.stage_candidate(
                x, drift_detected=drift, anomaly_score=baseline_p,
                source_event_id=source_event_id,
            )
            if oracle_candidate.status == "quarantined":
                # Dataset labels are used only for this explicit oracle upper bound.
                oracle_decision = oracle_gate.review_candidate(
                    oracle_candidate.candidate_id,
                    reviewer_id="offline-dataset-oracle",
                    reviewer_authorized=True,
                    benign_confirmed=(y == 0),
                )
                counts["accepted_oracle"] += int(oracle_decision.status == "committed")
                counts["accepted_oracle_attack"] += int(
                    oracle_decision.status == "committed" and y == 1
                )

            # Deliberately unsafe comparator: a self-score is treated as reviewer
            # feedback to reproduce the pseudo-label poisoning failure mode.
            pseudo_decision = pseudo.observe(
                x, drift_detected=drift, anomaly_score=baseline_p,
                analyst_confirmed_benign=(baseline_p <= 0.15),
            )
            counts["accepted_pseudo"] += int(pseudo_decision.accepted)
            counts["accepted_pseudo_attack"] += int(pseudo_decision.accepted and y == 1)

            # Production-path candidate: persist and quarantine, but no external
            # authenticated reviewer is available in this offline experiment.
            quarantine_decision = quarantine_gate.stage_candidate(
                x, drift_detected=drift, anomaly_score=baseline_p,
                source_event_id=source_event_id,
            )
            counts["staged_quarantine"] += int(quarantine_decision.status == "quarantined")
            counts["quarantine_capacity_rejections"] += int(
                quarantine_decision.reason == "quarantine_capacity_exhausted"
            )
            # No review_candidate call is made: an unreviewed sample must not adapt.
        counts["pending_quarantine"] += quarantine_ledger.pending_count
        counts["accepted_quarantine"] += quarantined.adaptation_count
        counts["accepted_quarantine_attack"] += 0

    for key in (
        "baseline_predictions", "oracle_predictions", "pseudo_predictions",
        "quarantine_predictions",
    ):
        values[key] = np.asarray(values[key], dtype=np.int64)
    for key in (
        "baseline_probabilities", "oracle_probabilities", "pseudo_probabilities",
        "quarantine_probabilities",
    ):
        values[key] = np.asarray(values[key], dtype=np.float64)
    values["groups"] = np.asarray(values["groups"], dtype=str)
    values["drift_flags"] = np.asarray(values["drift_flags"], dtype=bool)
    return {**values, **counts}


def _adversarial_replay_stress(
    attack_features, attack_probabilities, *, replay_rounds: int = 5,
):
    if len(attack_features) != len(attack_probabilities):
        raise ValueError("attack replay features and probabilities must align")
    pseudo = GatedFeatureAdapter(
        len(FEATURE_NAMES), anomaly_score_threshold=0.15,
        learning_rate=0.02, max_updates=100, max_mean_step=0.25,
    )
    trusted = GatedFeatureAdapter(
        len(FEATURE_NAMES), anomaly_score_threshold=0.15,
        learning_rate=0.02, max_updates=100, max_mean_step=0.25,
    )
    pseudo.initialize([0.0] * len(FEATURE_NAMES))
    trusted.initialize([0.0] * len(FEATURE_NAMES))
    accepted = attempts = staged = capacity_rejections = 0
    with tempfile.TemporaryDirectory(prefix="tta-poisoning-quarantine-") as temporary:
        ledger = SQLitePseudoLabelQuarantine(
            Path(temporary) / "adversarial-quarantine.sqlite3",
            feature_count=len(FEATURE_NAMES),
            max_pending=256,
        )
        trusted_gate = QuarantinedFeatureAdapter(trusted, ledger)
        for replay_round in range(replay_rounds):
            for row_index, (x, probability) in enumerate(zip(attack_features, attack_probabilities)):
                attempts += 1
                accepted += int(pseudo.observe(
                    x, drift_detected=True, anomaly_score=float(probability),
                    analyst_confirmed_benign=(float(probability) <= 0.15),
                ).accepted)
                staged_decision = trusted_gate.stage_candidate(
                    x,
                    drift_detected=True,
                    anomaly_score=float(probability),
                    source_event_id=f"adversarial-replay:{replay_round}:{row_index}",
                )
                staged += int(staged_decision.status == "quarantined")
                capacity_rejections += int(
                    staged_decision.reason == "quarantine_capacity_exhausted"
                )
        pending_before_rollback = ledger.pending_count
        committed_before_rollback = ledger.committed_count
        rollback = trusted_gate.rollback(
            reviewer_id="automated-adversarial-test-operator",
            reviewer_authorized=True,
        )
        pending_after_rollback = ledger.pending_count
        committed_after_rollback = ledger.committed_count
        trusted_updates_after_rollback = trusted.adaptation_count
        audit_action_counts = dict(Counter(row["action"] for row in ledger.audit_log))
    return {
        "attack_rows_per_round": int(len(attack_features)),
        "replay_rounds": replay_rounds,
        "attempted_attack_updates": attempts,
        "confidence_only_accepted_attack_updates": accepted,
        "confidence_only_attack_acceptance_rate": float(accepted / attempts) if attempts else 0.0,
        "confidence_only_final_update_count": int(pseudo.state["adaptation_count"]),
        "trusted_feedback_accepted_attack_updates": committed_before_rollback,
        "trusted_feedback_attack_acceptance_rate": float(committed_before_rollback / attempts) if attempts else 0.0,
        "durable_quarantine_staged_candidates": staged,
        "durable_quarantine_pending_before_rollback": pending_before_rollback,
        "durable_quarantine_capacity_rejections": capacity_rejections,
        "durable_quarantine_committed_updates_before_rollback": committed_before_rollback,
        "durable_quarantine_pending_after_rollback": pending_after_rollback,
        "durable_quarantine_committed_after_rollback": committed_after_rollback,
        "trusted_adapter_updates_after_rollback": trusted_updates_after_rollback,
        "authorized_rollback_status": rollback.status,
        "audit_action_counts": audit_action_counts,
        "final_adapter_mean": pseudo.state["mean"],
        "protocol": (
            "held-out attack feature rows replayed five times with drift forced true; "
            "unsafe confidence-only self-training compared with durable SQLite quarantine; "
            "no reviewer approval is supplied; authorized rollback rejects pending candidates"
        ),
    }


def run() -> dict[str, Any]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tqh-c2-tta-") as temporary:
        train_frame, test_frame, downloads = _load_archives(Path(temporary))

    validation_mask = (
        (train_frame["interval_s"].astype(float) == 3600.0)
        & (train_frame["jitter_pct"].astype(float) == 70.0)
    )
    train_mask = ~validation_mask
    train_raw = train_frame.loc[train_mask].reset_index(drop=True)
    validation_raw = train_frame.loc[validation_mask].reset_index(drop=True)
    train_recon_excluded = int((~binary_eligible_mask(train_raw)).sum())
    validation_recon_excluded = int((~binary_eligible_mask(validation_raw)).sum())
    train_raw = train_raw.loc[binary_eligible_mask(train_raw)].reset_index(drop=True)
    validation_raw = validation_raw.loc[binary_eligible_mask(validation_raw)].reset_index(drop=True)
    if train_raw["capture_id"].isin(validation_raw["capture_id"]).any():
        raise RuntimeError("capture leakage between training and validation")
    if set(train_raw["capture_id"]) & set(test_frame["capture_id"]):
        raise RuntimeError("capture leakage between train and held-out Testbed D")

    train_x_all, train_valid = derive_features(train_raw)
    train_y_all = labels_from_frame(train_raw)
    train_x = train_x_all
    train_y = train_y_all[train_valid]
    validation_raw = validation_raw.copy()
    validation_x_all, validation_valid = derive_features(validation_raw)
    validation_y_all = labels_from_frame(validation_raw)
    validation_x = validation_x_all
    validation_y = validation_y_all[validation_valid]
    if set(np.unique(train_y)) != {0, 1} or set(np.unique(validation_y)) != {0, 1}:
        raise RuntimeError("both labels must be present in training and validation partitions")

    scaler = StandardScaler()
    train_scaled = scaler.fit_transform(train_x)
    validation_scaled = scaler.transform(validation_x)
    model = LogisticRegression(
        class_weight="balanced", max_iter=2000, random_state=42, solver="liblinear"
    )
    model.fit(train_scaled, train_y)
    validation_probabilities = model.predict_proba(validation_scaled)[:, 1]
    threshold = select_threshold(validation_y, validation_probabilities, max_fpr=0.05)

    test_frame = test_frame.sort_values(["capture_id", "ts"], kind="mergesort").reset_index(drop=True)
    test_recon_excluded = int((~binary_eligible_mask(test_frame)).sum())
    test_frame = test_frame.loc[binary_eligible_mask(test_frame)].reset_index(drop=True)
    test_x_all, test_valid = derive_features(test_frame)
    test_y_all = labels_from_frame(test_frame)
    test_frame = test_frame.loc[test_valid].reset_index(drop=True)
    test_x = test_x_all
    test_y = test_y_all[test_valid]
    test_scaled = scaler.transform(test_x)

    with tempfile.TemporaryDirectory(prefix="tqh-c2-tta-quarantine-") as quarantine_temp:
        stream_by_seed = {
            seed: _evaluate_stream(
                test_frame, test_scaled, test_y, model, threshold,
                quarantine_root=Path(quarantine_temp) / str(seed), seed=seed,
            )
            for seed in (42, 43, 44)
        }
    primary = stream_by_seed[42]
    baseline_predictions = primary["baseline_predictions"].tolist()
    oracle_predictions = primary["oracle_predictions"].tolist()
    pseudo_predictions = primary["pseudo_predictions"].tolist()
    quarantine_predictions = primary["quarantine_predictions"].tolist()
    baseline_probabilities = primary["baseline_probabilities"].tolist()
    oracle_probabilities = primary["oracle_probabilities"].tolist()
    pseudo_probabilities = primary["pseudo_probabilities"].tolist()
    quarantine_probabilities = primary["quarantine_probabilities"].tolist()
    accepted_oracle = primary["accepted_oracle"]
    accepted_pseudo = primary["accepted_pseudo"]
    accepted_oracle_attack = primary["accepted_oracle_attack"]
    accepted_pseudo_attack = primary["accepted_pseudo_attack"]
    staged_quarantine = primary["staged_quarantine"]
    pending_quarantine = primary["pending_quarantine"]
    accepted_quarantine = primary["accepted_quarantine"]
    quarantine_capacity_rejections = primary["quarantine_capacity_rejections"]
    drift_observations = primary["drift_observations"]
    drift_flags = primary["drift_flags"].tolist()
    capture_groups = primary["groups"].tolist()

    baseline_array = np.asarray(baseline_predictions, dtype=np.int64)
    oracle_array = np.asarray(oracle_predictions, dtype=np.int64)
    pseudo_array = np.asarray(pseudo_predictions, dtype=np.int64)
    quarantine_array = np.asarray(quarantine_predictions, dtype=np.int64)
    baseline_probability_array = np.asarray(baseline_probabilities, dtype=np.float64)
    oracle_probability_array = np.asarray(oracle_probabilities, dtype=np.float64)
    pseudo_probability_array = np.asarray(pseudo_probabilities, dtype=np.float64)
    quarantine_probability_array = np.asarray(quarantine_probabilities, dtype=np.float64)
    groups = np.asarray(capture_groups, dtype=str)
    temporal_drift = temporal_drift_diagnostic(
        test_frame, test_y, np.asarray(drift_flags, dtype=bool)
    )
    causal_alerts = {
        "frozen": causal_classifier_alert_delay(test_frame, test_y, baseline_array),
        "oracle_confirmed_benign_upper_bound": causal_classifier_alert_delay(test_frame, test_y, oracle_array),
        "pseudo_label_gated": causal_classifier_alert_delay(test_frame, test_y, pseudo_array),
        "quarantine_no_unreviewed_update": causal_classifier_alert_delay(test_frame, test_y, quarantine_array),
    }
    multi_seed_details: dict[str, Any] = {}
    frozen_fprs, frozen_recalls, pseudo_fprs, pseudo_recalls = [], [], [], []
    quarantine_fprs, quarantine_recalls = [], []
    for seed, stream in stream_by_seed.items():
        frozen_metrics = metrics(test_y, stream["baseline_predictions"])
        pseudo_metrics = metrics(test_y, stream["pseudo_predictions"])
        quarantine_metrics = metrics(test_y, stream["quarantine_predictions"])
        frozen_fprs.append(frozen_metrics["false_positive_rate"])
        frozen_recalls.append(frozen_metrics["recall"])
        pseudo_fprs.append(pseudo_metrics["false_positive_rate"])
        pseudo_recalls.append(pseudo_metrics["recall"])
        quarantine_fprs.append(quarantine_metrics["false_positive_rate"])
        quarantine_recalls.append(quarantine_metrics["recall"])
        multi_seed_details[str(seed)] = {
            "frozen": frozen_metrics,
            "pseudo_label_gated": pseudo_metrics,
            "quarantine_no_unreviewed_update": quarantine_metrics,
            "accepted_pseudo_updates": stream["accepted_pseudo"],
            "accepted_pseudo_attack_updates": stream["accepted_pseudo_attack"],
            "staged_quarantine_candidates": stream["staged_quarantine"],
            "pending_quarantine_candidates": stream["pending_quarantine"],
            "accepted_quarantine_updates": stream["accepted_quarantine"],
            "quarantine_capacity_rejections": stream["quarantine_capacity_rejections"],
            "drift_windows_signalled": stream["drift_observations"],
            "causal_alert_delay": causal_classifier_alert_delay(test_frame, test_y, stream["pseudo_predictions"]),
            "quarantine_causal_alert_delay": causal_classifier_alert_delay(test_frame, test_y, stream["quarantine_predictions"]),
        }
    multi_seed_summary = {
        "seeds": [42, 43, 44],
        "seed_scope": "KSWIN detector randomness only; classifier and split are fixed",
        "frozen_mean_fpr": float(np.mean(frozen_fprs)),
        "frozen_fpr_range": [float(np.min(frozen_fprs)), float(np.max(frozen_fprs))],
        "frozen_mean_attack_recall": float(np.mean(frozen_recalls)),
        "pseudo_mean_fpr": float(np.mean(pseudo_fprs)),
        "pseudo_fpr_range": [float(np.min(pseudo_fprs)), float(np.max(pseudo_fprs))],
        "pseudo_mean_attack_recall": float(np.mean(pseudo_recalls)),
        "quarantine_mean_fpr": float(np.mean(quarantine_fprs)),
        "quarantine_fpr_range": [float(np.min(quarantine_fprs)), float(np.max(quarantine_fprs))],
        "quarantine_mean_attack_recall": float(np.mean(quarantine_recalls)),
    }
    adversarial_poisoning = _adversarial_replay_stress(
        test_scaled[test_y == 1],
        primary["baseline_probabilities"][test_y == 1],
        replay_rounds=5,
    )
    results = {
        "frozen": {
            "metrics": metrics(test_y, baseline_array),
            "ranking_metrics": ranking_metrics(test_y, baseline_probability_array),
            "fixed_0_5_threshold_diagnostic": metrics(test_y, baseline_probability_array >= 0.5),
            "group_bootstrap_95": _bootstrap_group_intervals(test_y, baseline_array, groups),
            "causal_classifier_alert_delay": causal_alerts["frozen"],
        },
        "oracle_confirmed_benign_upper_bound": {
            "metrics": metrics(test_y, oracle_array),
            "ranking_metrics": ranking_metrics(test_y, oracle_probability_array),
            "fixed_0_5_threshold_diagnostic": metrics(test_y, oracle_probability_array >= 0.5),
            "group_bootstrap_95": _bootstrap_group_intervals(test_y, oracle_array, groups),
            "causal_classifier_alert_delay": causal_alerts["oracle_confirmed_benign_upper_bound"],
            "accepted_updates": accepted_oracle,
            "accepted_attack_updates": accepted_oracle_attack,
            "feedback_source": "held-out ground-truth label; oracle upper bound only, not a deployable feedback source",
        },
        "pseudo_label_gated": {
            "metrics": metrics(test_y, pseudo_array),
            "ranking_metrics": ranking_metrics(test_y, pseudo_probability_array),
            "fixed_0_5_threshold_diagnostic": metrics(test_y, pseudo_probability_array >= 0.5),
            "group_bootstrap_95": _bootstrap_group_intervals(test_y, pseudo_array, groups),
            "causal_classifier_alert_delay": causal_alerts["pseudo_label_gated"],
            "accepted_updates": accepted_pseudo,
            "accepted_attack_updates": accepted_pseudo_attack,
            "feedback_source": "model probability <= 0.15; self-training proxy, not independent analyst confirmation",
        },
        "quarantine_no_unreviewed_update": {
            "metrics": metrics(test_y, quarantine_array),
            "ranking_metrics": ranking_metrics(test_y, quarantine_probability_array),
            "fixed_0_5_threshold_diagnostic": metrics(test_y, quarantine_probability_array >= 0.5),
            "group_bootstrap_95": _bootstrap_group_intervals(test_y, quarantine_array, groups),
            "causal_classifier_alert_delay": causal_alerts["quarantine_no_unreviewed_update"],
            "staged_candidates": staged_quarantine,
            "pending_candidates": pending_quarantine,
            "accepted_updates": accepted_quarantine,
            "capacity_rejections": quarantine_capacity_rejections,
            "feedback_source": "durable SQLite quarantine; no authenticated reviewer was present, so no candidate was applied",
        },
    }
    report = {
        "experiment_id": "tqh-c2-testbed-d-tta-v2-persistent-quarantine",
        "dataset": {
            "name": "TQH-C2", "version": "1.2.5",
            "doi": "10.5281/zenodo.23905375", "license": "CC BY 4.0",
            "train_validation_profiles": ["A_sliver_tls", "B_merlin_quic", "C_mythic_http"],
            "held_out_test_profile": "D_merlin_http2_tls",
            "held_out_rows": int(len(test_y)),
            "label_counts": {"benign": int(np.sum(test_y == 0)), "malicious_c2": int(np.sum(test_y == 1))},
            "held_out_captures": int(len(np.unique(groups))),
            "train_rows": int(len(train_y)),
            "validation_rows": int(len(validation_y)),
            "train_capture_count": int(train_raw["capture_id"].nunique()),
            "validation_capture_count": int(validation_raw["capture_id"].nunique()),
            "label_mapping": {"benign": 0, "benign_external": 0, "malicious_c2": 1, "malicious_recon": "excluded (y encodes C2 only)"},
            "excluded_malicious_recon_rows": {"train": train_recon_excluded, "validation": validation_recon_excluded, "test": test_recon_excluded},
            "feature_names": list(FEATURE_NAMES),
            "identifier_fields_used_as_model_features": False,
            "raw_payload_used": False,
            "feature_exclusions": ["uid", "orig_h", "resp_h", "orig_p", "resp_p", "JA4 fingerprints", "profile/capture metadata"],
            "downloads": downloads,
        },
        "protocol": {
            "split": "Train on A/B/C except validation captures (interval=3600,jitter=70); validate on those held-out capture IDs; test only on all D captures.",
            "test_order": "Within each held-out capture, rows sorted by source timestamp; KSWIN and TTA state reset at each capture boundary.",
            "threshold": threshold,
            "threshold_selection": "highest validation recall subject to validation FPR <= 0.05",
            "classifier": "class-weighted logistic regression; train-only StandardScaler",
            "drift": {"detector": "River KSWIN", "window_size": 100, "stat_size": 30, "family_alpha": 0.01, "features": list(FEATURE_NAMES), "random_seeds": [42, 43, 44]},
            "adaptation": {"algorithm": "GatedFeatureAdapter online mean/variance", "learning_rate": 0.02, "max_updates_per_capture": 100, "update_anomaly_score_max": 0.15, "production_gate": "QuarantinedFeatureAdapter + SQLitePseudoLabelQuarantine; persist candidate first; require authenticated reviewer approval and explicit benign confirmation before applying; restart rehydrates committed updates; authorized rollback resets the adapter and marks committed candidates rolled_back"},
        },
        "drift_windows_signalled": drift_observations,
        "temporal_drift_diagnostic": temporal_drift,
        "multi_seed_comparison": multi_seed_summary,
        "multi_seed_details": multi_seed_details,
        "adversarial_poisoning_stress": adversarial_poisoning,
        "results": results,
        "limitations": [
            "This is a controlled testbed cross-transport evaluation, not enterprise traffic or general production IDS performance.",
            "Testbed D shares the Merlin C2 framework with Testbed B; this is a transport/profile holdout, not a fully independent adversary.",
            "Oracle-confirmed adaptation uses held-out labels only as a retrospective upper bound; it is not a deployable feedback channel.",
            "The confidence-only comparator deliberately reproduces unsafe self-training and may accept misclassified attacks; accepted_attack_updates is reported as a poisoning diagnostic. The durable quarantine path stages candidates and never applies one without a reviewer; the offline run has no human reviewer, so pending candidates remain quarantined.",
            "The SQLite quarantine ledger is durable and audited but the production authentication adapter that verifies real reviewer JWT/role/tenant claims must be wired by the deployment operator; the repository controller accepts an already-authenticated reviewer decision.",
            "KSWIN feature-shift timing remains retrospective; causal_classifier_alert_delay separately measures emitted classifier alerts in timestamp-order replay, not end-to-end production delivery latency.",
            "The three-seed comparison varies KSWIN randomness only; the deterministic logistic classifier is not retrained per seed.",
            "The forced-drift replay stress uses held-out attack feature rows and is a controlled simulation, not an independent attacker campaign.",
            "TQH-C2 benign background is independently labelled within the controlled testbed but is not representative of all benign Internet or enterprise traffic.",
        ],
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    report_path = OUTPUT / "tqh-c2-tta-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report["report_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


if __name__ == "__main__":
    run()
