"""Bounded CESNET-QUIC22 temporal drift reader.

This adapter never downloads datasets. It requires a pre-existing DataZoo XS
cache and records only flow-summary metrics, first-packet time, and aggregated
application-class counts. Source/destination IPs, ports, SNI, and user-agent
fields are discarded in memory and are never written to the report.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from services.wire_ml.drift import EncryptedFlowDriftMonitor, FLOW_DRIFT_FEATURES

DATASET_DOI = "10.5281/zenodo.7963302"
DATASET_RECORD_URL = "https://zenodo.org/records/7963302"
DATASET_ARTICLE_DOI = "10.1016/j.dib.2023.108888"
DATASET_LICENSE = None
DATASET_LICENSE_STATUS = "RIGHTS_NOT_DISPLAYED_ON_RETRIEVED_ZENODO_RECORD_MANUAL_REVIEW_REQUIRED"
DATAZOO_CODE_LICENSE = "BSD-3-Clause"
DATASET_SIZE_SAMPLES = {"XS": 10_000_000}
DEFAULT_WEEKS = ("W-2022-44", "W-2022-45", "W-2022-46", "W-2022-47")
REQUIRED_FLOWSTAT_FIELDS = (
    "BYTES",
    "BYTES_REV",
    "PACKETS",
    "PACKETS_REV",
    "DURATION",
    "PPI_LEN",
)
RETAINED_OTHER_FIELD = "TIME_FIRST"


def require_cached_quic22_xs(data_root: str | Path) -> tuple[Path, Path, Path]:
    """Require the XS HDF5 and service map before importing DataZoo.

    CESNET DataZoo downloads automatically from its constructor when a cache
    file is missing. This guard makes that behaviour unreachable from this
    script: there is no implicit network access or dataset acquisition.
    """
    root = Path(data_root).expanduser().resolve()
    cache_dir = root / "XS"
    database_path = cache_dir / "CESNET-QUIC22-XS.h5"
    service_map_path = cache_dir / "servicemap.csv"
    missing = [path for path in (database_path, service_map_path) if not path.is_file()]
    if missing:
        missing_text = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(
            "CESNET-QUIC22 XS cache is not already staged. No download was attempted. "
            f"Missing: {missing_text}. Use a free research runtime with an approved "
            "XS cache; do not stage the full archive on the laptop."
        )
    return root, database_path, service_map_path


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _numeric(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be numeric, not boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result


def _nearest_rank_percentile(values: Sequence[float], quantile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil(quantile * len(ordered)) - 1)
    return float(ordered[index])


def derive_quic_flow_features(
    ppi_row: Sequence[Sequence[float]],
    flowstats_row: Sequence[float],
    *,
    ppi_feature_names: Sequence[str],
    flowstat_feature_names: Sequence[str],
) -> dict[str, float]:
    """Map one CESNET DataZoo PPI/flow-stats row to Chain2Wire drift features."""
    ppi_names = list(ppi_feature_names)
    flow_names = list(flowstat_feature_names)
    required_ppi = ("IPT", "SIZE")
    for name in required_ppi:
        if name not in ppi_names:
            raise ValueError(f"DataZoo PPI feature {name!r} is unavailable")
    required_flow = set(REQUIRED_FLOWSTAT_FIELDS)
    missing_flow = sorted(required_flow - set(flow_names))
    if missing_flow:
        raise ValueError(f"DataZoo flow-stat fields are missing: {missing_flow}")

    if len(ppi_row) != len(ppi_names):
        raise ValueError("PPI row channel count does not match PPI metadata")
    if len(flowstats_row) != len(flow_names):
        raise ValueError("flow-stats row length does not match flow-stat metadata")

    flow_values = {
        name: _numeric(flowstats_row[flow_names.index(name)], name)
        for name in REQUIRED_FLOWSTAT_FIELDS
    }
    ppi_len_float = flow_values["PPI_LEN"]
    if ppi_len_float < 0 or not ppi_len_float.is_integer():
        raise ValueError("PPI_LEN must be a non-negative integer")
    ppi_len = int(ppi_len_float)
    size_channel = ppi_row[ppi_names.index("SIZE")]
    iat_channel = ppi_row[ppi_names.index("IPT")]
    if ppi_len < 1:
        raise ValueError("flow has no valid PPI packets")
    if ppi_len > len(size_channel) or ppi_len > len(iat_channel):
        raise ValueError("PPI_LEN exceeds the available PPI sequence length")

    inter_packet_times = [
        _numeric(iat_channel[index], f"IPT[{index}]")
        for index in range(1, ppi_len)
    ]
    if any(value < 0 for value in inter_packet_times):
        raise ValueError("PPI inter-packet times must be non-negative")
    # DataZoo defines the first packet IPT as zero; it is not an interval.
    inter_packet_times = [value for value in inter_packet_times if value > 0]

    forward_bytes = flow_values["BYTES"]
    reverse_bytes = flow_values["BYTES_REV"]
    forward_packets = flow_values["PACKETS"]
    reverse_packets = flow_values["PACKETS_REV"]
    duration = flow_values["DURATION"]
    numeric_flow_values = {
        "BYTES": forward_bytes,
        "BYTES_REV": reverse_bytes,
        "PACKETS": forward_packets,
        "PACKETS_REV": reverse_packets,
        "DURATION": duration,
    }
    for name, value in numeric_flow_values.items():
        if value < 0:
            raise ValueError(f"{name} must be non-negative")
    total_bytes = forward_bytes + reverse_bytes
    total_packets = forward_packets + reverse_packets
    if ppi_len > total_packets:
        raise ValueError("PPI_LEN cannot exceed the total flow packet count")
    ratio = (
        forward_bytes / reverse_bytes
        if reverse_bytes > 0
        else float(forward_bytes > 0)
    )
    packets_per_second = total_packets / duration if duration > 0 else 0.0

    features = {
        # BYTES/PACKETS describe the complete bidirectional flow. PPI only
        # covers the first 30 packets and is not used for this mean.
        "mean_packet_bytes": total_bytes / total_packets if total_packets > 0 else 0.0,
        # p95 IAT is intentionally scoped to the available first-30-packet PPI.
        "p95_iat_ms": _nearest_rank_percentile(inter_packet_times, 0.95),
        "source_destination_byte_ratio": ratio,
        "packets_per_second": packets_per_second,
    }
    for name in FLOW_DRIFT_FEATURES:
        if name not in features or not math.isfinite(features[name]):
            raise ValueError(f"derived drift feature {name!r} is missing or non-finite")
    return features


def _epoch_seconds(value: Any) -> float:
    if hasattr(value, "timestamp"):
        try:
            timestamp = float(value.timestamp())
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("TIME_FIRST must contain a valid timestamp") from exc
    elif isinstance(value, str):
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError as exc:
            raise ValueError("TIME_FIRST string is not ISO-8601") from exc
    else:
        timestamp = _numeric(value, "TIME_FIRST")
    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError("TIME_FIRST must be a finite non-negative timestamp")
    return timestamp


def evaluate_quic_batches(
    batches: Iterable[tuple[Any, Any, Any, Any]],
    *,
    period_name: str,
    monitor: EncryptedFlowDriftMonitor,
    ppi_feature_names: Sequence[str],
    flowstat_feature_names: Sequence[str],
    max_flows: int,
    sequence_start: int,
    previous_timestamp: float | None,
) -> tuple[dict[str, Any], int, float | None]:
    """Process sequential DataZoo batches, discarding all non-time metadata."""
    if max_flows < 1:
        raise ValueError("max_flows must be positive")
    week_app_counts: Counter[str] = Counter()
    week_signal_counts: Counter[str] = Counter()
    first_signals: dict[str, dict[str, Any]] = {}
    timestamp = previous_timestamp
    processed = 0
    sequence_index = sequence_start

    for batch in batches:
        if not isinstance(batch, (tuple, list)) or len(batch) != 4:
            raise ValueError("DataZoo batch must be (other_fields, PPI, flowstats, APP_labels)")
        other_fields, ppi_batch, flowstats_batch, app_labels = batch
        batch_len = len(ppi_batch)
        if len(flowstats_batch) != batch_len or len(app_labels) != batch_len:
            raise ValueError("DataZoo batch arrays have inconsistent sample counts")
        if not hasattr(other_fields, "iloc") or len(other_fields) != batch_len:
            raise ValueError("DataZoo other_fields must be a row-aligned pandas DataFrame")

        # Extract only timestamps, then release the original metadata frame. The
        # DataZoo frame also contains IPs, ports, SNI, user agents and IDs; none
        # of those values are retained by this experiment.
        try:
            timestamp_values = [
                other_fields.iloc[row_index][RETAINED_OTHER_FIELD]
                for row_index in range(batch_len)
            ]
        except (KeyError, TypeError) as exc:
            raise ValueError("DataZoo batch must include TIME_FIRST") from exc
        del other_fields

        for row_index in range(batch_len):
            current_timestamp = _epoch_seconds(timestamp_values[row_index])
            if timestamp is not None and current_timestamp < timestamp:
                raise ValueError(
                    f"DataZoo sequential loader is not chronological in period {period_name}"
                )
            timestamp = current_timestamp

            features = derive_quic_flow_features(
                ppi_batch[row_index],
                flowstats_batch[row_index],
                ppi_feature_names=ppi_feature_names,
                flowstat_feature_names=flowstat_feature_names,
            )
            # APP is an application/service label only. It is never used as an
            # attack label or a model target in this drift experiment.
            app_label = str(app_labels[row_index])
            if not app_label or app_label.lower() in {"nan", "none"}:
                app_label = "UNSPECIFIED"
            week_app_counts[app_label] += 1

            signal = monitor.update(
                features,
                window_id=f"{period_name}-{sequence_index:09d}",
                timestamp=current_timestamp,
            )
            for feature_name in signal.drift_features:
                week_signal_counts[feature_name] += 1
                if feature_name not in first_signals:
                    first_signals[feature_name] = {
                        "sequence_index": sequence_index,
                        "timestamp": current_timestamp,
                    }

            processed += 1
            sequence_index += 1
            if processed >= max_flows:
                break
        if processed >= max_flows:
            break

    if processed == 0:
        raise ValueError(f"DataZoo returned no flows for period {period_name}")
    return (
        {
            "period_name": period_name,
            "flow_count": processed,
            "unique_application_classes": len(week_app_counts),
            "application_class_counts": dict(sorted(week_app_counts.items())),
            "drift_signal_counts_by_feature": {
                feature: week_signal_counts[feature]
                for feature in FLOW_DRIFT_FEATURES
            },
            "first_drift_signal_by_feature": first_signals,
            "distribution_signals_are_not_attack_verdicts": True,
        },
        sequence_index,
        timestamp,
    )


def run_dataset_experiment(
    dataset: Any,
    *,
    config_factory: Any,
    fixed_apps_selection: Any,
    fixed_known_apps: Sequence[str],
    sequential_order: Any,
    weeks: Sequence[str] = DEFAULT_WEEKS,
    max_flows_per_week: int = 5_000,
    seed: int = 42,
    family_alpha: float = 0.01,
    window_size: int = 100,
    stat_size: int = 30,
) -> dict[str, Any]:
    if len(weeks) < 2 or len(set(weeks)) != len(weeks):
        raise ValueError("weeks must contain at least two unique, ordered periods")
    if max_flows_per_week < 1:
        raise ValueError("max_flows_per_week must be positive")
    unknown_weeks = [week for week in weeks if week not in dataset.time_periods]
    if unknown_weeks:
        raise ValueError(f"periods are not available in CESNET-QUIC22: {unknown_weeks}")
    ordered_weeks = tuple(sorted(weeks, key=lambda value: dataset.time_periods[value][0]))
    if tuple(weeks) != ordered_weeks:
        raise ValueError("weeks must be supplied in chronological order")
    ppi_feature_names = list(dataset.metadata.ppi_features)
    flowstat_feature_names: list[str] | None = None
    monitor = EncryptedFlowDriftMonitor(
        family_alpha=family_alpha,
        window_size=window_size,
        stat_size=stat_size,
        seed=seed,
    )
    weekly_results: list[dict[str, Any]] = []
    sequence_index = 0
    previous_timestamp: float | None = None

    for week_index, period_name in enumerate(weeks):
        if period_name not in dataset.time_periods:
            raise ValueError(f"period {period_name!r} is not available in CESNET-QUIC22")
        config = config_factory(
            dataset=dataset,
            train_period_name=period_name,
            need_val_set=False,
            need_test_set=False,
            apps_selection=fixed_apps_selection,
            apps_selection_fixed_known=list(fixed_known_apps),
            apps_selection_fixed_unknown=[],
            min_train_samples_per_app=0,
            random_state=seed + week_index,
            train_workers=0,
            batch_size=512,
            train_size=max_flows_per_week,
            train_dataloader_order=sequential_order,
            train_dataloader_seed=seed + week_index,
            return_other_fields=True,
            return_tensors=False,
            disable_label_encoding=True,
            use_packet_histograms=False,
            use_tcp_features=False,
            use_push_flags=False,
        )
        dataset.set_dataset_config_and_initialize(
            config,
            disable_indices_cache=True,
        )
        try:
            flowstat_feature_names = list(
                dataset.dataset_config.get_flowstats_feature_names_expanded()
            )
            weekly_result, sequence_index, previous_timestamp = evaluate_quic_batches(
                dataset.get_train_dataloader(),
                period_name=period_name,
                monitor=monitor,
                ppi_feature_names=ppi_feature_names,
                flowstat_feature_names=flowstat_feature_names,
                max_flows=max_flows_per_week,
                sequence_start=sequence_index,
                previous_timestamp=previous_timestamp,
            )
            weekly_results.append(weekly_result)
        finally:
            # DataZoo exposes cleanup on the underlying PyTablesDataset rather
            # than on the top-level CESNET_QUIC22 wrapper.
            train_dataset = getattr(dataset, "train_dataset", None)
            cleanup = getattr(train_dataset, "cleanup", None)
            if callable(cleanup):
                cleanup()

    return {
        "experiment_id": "m7-e3-cesnet-quic22-observational-drift-v1",
        "task": "chronological_flow_distribution_monitoring",
        "status": "PUBLIC_TRAFFIC_OBSERVATIONAL_EVALUATION",
        "dataset": {
            "dataset_id": "CESNET-QUIC22",
            "dataset_doi": DATASET_DOI,
            "dataset_record_url": DATASET_RECORD_URL,
            "dataset_article_doi": DATASET_ARTICLE_DOI,
            "dataset_license": DATASET_LICENSE,
            "dataset_license_status": DATASET_LICENSE_STATUS,
            "data_article_license_note": "The article is open access; the retrieved Zenodo dataset record does not expose a populated Rights/License value. Do not infer the dataset licence from DataZoo software or article access status.",
            "datazoo_code_license": DATAZOO_CODE_LICENSE,
            "datazoo_size": "XS",
            "datazoo_xs_max_samples": DATASET_SIZE_SAMPLES["XS"],
            "periods": list(weeks),
            "max_flows_per_period": max_flows_per_week,
            "payload_contents_used": False,
            "attack_labels_present": False,
            "feature_scopes": {
                "mean_packet_bytes": "whole-flow BYTES plus BYTES_REV divided by PACKETS plus PACKETS_REV",
                "p95_iat_ms": "observed positive inter-packet times in the first-30-packet PPI sequence only",
                "source_destination_byte_ratio": "whole-flow BYTES divided by BYTES_REV",
                "packets_per_second": "whole-flow packet count divided by DURATION",
            },
            "application_labels_semantics": "APP service/application and background classes; descriptive only, not maliciousness ground truth",
            "included_application_classes": sorted(dataset.available_classes),
            "ip_addresses_or_sni_written": False,
        },
        "detector": {
            "name": "River KSWIN per flow-summary feature",
            "family_alpha": family_alpha,
            "per_feature_alpha_bonferroni": monitor.per_feature_alpha,
            "window_size": window_size,
            "stat_size": stat_size,
            "seed": seed,
            "online_model_adaptation": False,
        },
        "results": {
            "total_flows_processed": sequence_index,
            "weekly_observations": weekly_results,
        },
        "interpretation": [
            "Drift signals describe changes in flow-feature distributions only and are not attack, exfiltration, or C2 verdicts.",
            "APP labels are web-service/application classes. They are descriptive context only and are not malicious-activity ground truth.",
            "No false-positive rate, recall, precision, or detection-delay claim is valid because this dataset does not supply verified attack ground truth for this task.",
            "The selected XS subset and per-period sample cap define a bounded observational subset, not the full 153-million-flow corpus.",
            "Only TIME_FIRST and aggregate APP counts are retained from auxiliary metadata. Source/destination IPs, ports, QUIC SNI, and user-agent fields are not persisted.",
        ],
    }


def run_cached_experiment(
    data_root: str | Path,
    *,
    confirm_dataset_rights_review: bool = False,
    weeks: Sequence[str] = DEFAULT_WEEKS,
    max_flows_per_week: int = 5_000,
    seed: int = 42,
    family_alpha: float = 0.01,
    window_size: int = 100,
    stat_size: int = 30,
) -> dict[str, Any]:
    if not confirm_dataset_rights_review:
        raise PermissionError(
            "The retrieved Zenodo dataset record does not expose a populated "
            "Rights/License value. Review and clear the data-use terms before "
            "processing any cached CESNET-QUIC22 source."
        )
    root, database_path, service_map_path = require_cached_quic22_xs(data_root)
    try:
        from cesnet_datazoo.config import AppSelection, DataLoaderOrder, DatasetConfig
        from cesnet_datazoo.datasets import CESNET_QUIC22
    except ImportError as exc:
        raise RuntimeError(
            "cesnet-datazoo is not installed in this runtime. No installation or "
            "download was attempted. Use an already-provisioned free research runtime."
        ) from exc

    # The preflight above is essential: CESNET_QUIC22.__init__ downloads missing
    # files automatically, so construction is forbidden until both files exist.
    dataset = CESNET_QUIC22(
        str(root),
        size="XS",
        database_checks_at_init=True,
        silent=True,
    )
    try:
        result = run_dataset_experiment(
            dataset,
            config_factory=DatasetConfig,
            fixed_apps_selection=AppSelection.FIXED,
            fixed_known_apps=list(dataset.available_classes),
            sequential_order=DataLoaderOrder.SEQUENTIAL,
            weeks=weeks,
            max_flows_per_week=max_flows_per_week,
            seed=seed,
            family_alpha=family_alpha,
            window_size=window_size,
            stat_size=stat_size,
        )
        result["dataset"]["datazoo_package_version"] = importlib.metadata.version("cesnet-datazoo")
        result["dataset"]["data_rights_review_acknowledged_by_operator"] = True
        result["dataset"]["rights_acknowledgement_is_not_a_license_grant"] = True
        result["dataset"]["cache_files"] = {
            "database": {
                "name": database_path.name,
                "size_bytes": database_path.stat().st_size,
                "sha256": sha256_file(database_path),
            },
            "service_map": {
                "name": service_map_path.name,
                "size_bytes": service_map_path.stat().st_size,
                "sha256": sha256_file(service_map_path),
            },
        }
        result["dataset"]["cache_source"] = "pre-existing local CESNET DataZoo XS cache; no download performed by Chain2Wire"
        return result
    finally:
        cleanup = getattr(dataset, "cleanup", None)
        if callable(cleanup):
            cleanup()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a bounded, no-download CESNET-QUIC22 XS temporal-drift observation."
    )
    parser.add_argument(
        "--data-root",
        required=True,
        help="Parent path containing an existing XS/CESNET-QUIC22-XS.h5 and XS/servicemap.csv",
    )
    parser.add_argument(
        "--confirm-dataset-rights-review",
        action="store_true",
        help="Confirm that the CESNET-QUIC22 source rights have been independently reviewed.",
    )
    parser.add_argument("--weeks", nargs="+", default=list(DEFAULT_WEEKS))
    parser.add_argument("--max-flows-per-week", type=int, default=5_000)
    parser.add_argument("--family-alpha", type=float, default=0.01)
    parser.add_argument("--window-size", type=int, default=100)
    parser.add_argument("--stat-size", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output",
        default="artifacts/drift/m7_e3_cesnet_quic22_observational.json",
    )
    args = parser.parse_args()

    result = run_cached_experiment(
        args.data_root,
        confirm_dataset_rights_review=args.confirm_dataset_rights_review,
        weeks=args.weeks,
        max_flows_per_week=args.max_flows_per_week,
        seed=args.seed,
        family_alpha=args.family_alpha,
        window_size=args.window_size,
        stat_size=args.stat_size,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
