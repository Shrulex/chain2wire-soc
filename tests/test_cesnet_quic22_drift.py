from datetime import datetime, timezone

import pytest

from eval.run_cesnet_quic22_drift import (
    DATASET_DOI,
    DATASET_LICENSE,
    derive_quic_flow_features,
    evaluate_quic_batches,
    require_cached_quic22_xs,
    run_cached_experiment,
    run_dataset_experiment,
)
from services.wire_ml.drift import EncryptedFlowDriftMonitor


PPI_NAMES = ["IPT", "DIR", "SIZE"]
FLOW_NAMES = [
    "BYTES",
    "BYTES_REV",
    "PACKETS",
    "PACKETS_REV",
    "DURATION",
    "PPI_LEN",
    "PPI_ROUNDTRIPS",
    "PPI_DURATION",
]


def _sample(ppi, *, timestamp, app="google-www", sizes=None, iats=None):
    sizes = sizes if sizes is not None else [100.0, 200.0, 300.0]
    iats = iats if iats is not None else [0.0, 10.0, 20.0]
    ppi_row = [
        list(iats),
        [1.0, -1.0, 1.0],
        list(sizes),
    ]
    flowstats = [300.0, 100.0, 2.0, 1.0, 0.3, 3.0, 2.0, 0.03]
    return (
        {
            "TIME_FIRST": datetime.fromtimestamp(timestamp, tz=timezone.utc),
            "ID": "flow-id-never-exported",
            "SRC_IP": "198.51.100.7",
            "DST_IP": "203.0.113.8",
            "QUIC_SNI": "private.example.invalid",
        },
        ppi_row,
        flowstats,
        app,
    )


class _FakeILoc:
    def __init__(self, rows):
        self.rows = rows

    def __getitem__(self, index):
        return self.rows[index]


class _FakeFrame:
    def __init__(self, rows):
        self.rows = rows
        self.iloc = _FakeILoc(rows)

    def __len__(self):
        return len(self.rows)


class _FakeDatasetConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def get_flowstats_feature_names_expanded(self):
        return FLOW_NAMES


class _FakeMetadata:
    ppi_features = PPI_NAMES


class _FakeClosableDataset:
    def __init__(self):
        self.cleanup_calls = 0

    def cleanup(self):
        self.cleanup_calls += 1


class _FakeDataset:
    def __init__(self):
        self.metadata = _FakeMetadata()
        self.available_classes = ["google-www", "youtube", "default-background"]
        self.train_dataset = None
        self.closed_train_datasets = []
        self.time_periods = {
            "W-2022-44": ["20221031", "20221101"],
            "W-2022-45": ["20221107", "20221108"],
        }
        self.dataset_config = None
        self.batches = {}
        self.configs = []

    def set_dataset_config_and_initialize(self, config, disable_indices_cache=False):
        assert disable_indices_cache is True
        self.dataset_config = config
        self.train_dataset = _FakeClosableDataset()
        self.closed_train_datasets.append(self.train_dataset)
        self.configs.append(config)

    def get_train_dataloader(self):
        period = self.dataset_config.kwargs["train_period_name"]
        return self.batches[period]


def _batch(samples):
    metadata_rows = [sample[0] for sample in samples]
    ppi = [sample[1] for sample in samples]
    flowstats = [sample[2] for sample in samples]
    labels = [sample[3] for sample in samples]
    return (_FakeFrame(metadata_rows), ppi, flowstats, labels)


def test_cesnet_quic22_flow_feature_mapping_matches_chain2wire_fields():
    ppi = [
        [0.0, 10.0, 20.0],
        [1.0, -1.0, 1.0],
        [100.0, 200.0, 300.0],
    ]
    flowstats = [300.0, 100.0, 2.0, 1.0, 0.3, 3.0, 2.0, 0.03]

    features = derive_quic_flow_features(
        ppi,
        flowstats,
        ppi_feature_names=PPI_NAMES,
        flowstat_feature_names=FLOW_NAMES,
    )

    # Mean bytes uses whole-flow counters (400 bytes / 3 packets), not only
    # the first-30-packet PPI sequence.
    assert features["mean_packet_bytes"] == pytest.approx(400.0 / 3.0)
    assert features["p95_iat_ms"] == pytest.approx(20.0)
    assert features["source_destination_byte_ratio"] == pytest.approx(3.0)
    assert features["packets_per_second"] == pytest.approx(10.0)
    assert set(features) == {
        "mean_packet_bytes",
        "p95_iat_ms",
        "source_destination_byte_ratio",
        "packets_per_second",
    }


def test_cesnet_quic22_feature_mapping_rejects_missing_and_invalid_metadata():
    ppi = [[0.0, 10.0, 20.0], [1.0, -1.0, 1.0], [100.0, 200.0, 300.0]]
    flowstats = [300.0, 100.0, 2.0, 1.0, 0.3, 3.0, 2.0, 0.03]

    with pytest.raises(ValueError, match="PPI feature"):
        derive_quic_flow_features(
            ppi,
            flowstats,
            ppi_feature_names=["IPT", "DIR"],
            flowstat_feature_names=FLOW_NAMES,
        )
    with pytest.raises(ValueError, match="flow-stat fields"):
        derive_quic_flow_features(
            ppi,
            flowstats,
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=["BYTES"],
        )
    with pytest.raises(ValueError, match="no valid PPI"):
        derive_quic_flow_features(
            ppi,
            [300.0, 100.0, 2.0, 1.0, 0.3, 0.0, 2.0, 0.03],
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
        )


def test_cached_quic22_xs_preflight_refuses_missing_cache_without_download(tmp_path):
    with pytest.raises(FileNotFoundError, match="No download was attempted"):
        require_cached_quic22_xs(tmp_path)


def test_cached_quic22_xs_preflight_accepts_only_preexisting_files(tmp_path):
    cache = tmp_path / "XS"
    cache.mkdir()
    database = cache / "CESNET-QUIC22-XS.h5"
    service_map = cache / "servicemap.csv"
    database.write_bytes(b"synthetic-hdf5-placeholder")
    service_map.write_text("Tag,Service Provider\n0,synthetic\n", encoding="utf-8")

    root, database_path, service_map_path = require_cached_quic22_xs(tmp_path)

    assert root == tmp_path.resolve()
    assert database_path == database.resolve()
    assert service_map_path == service_map.resolve()


def test_quic_batch_evaluator_keeps_only_summary_and_application_counts():
    samples = [
        _sample(None, timestamp=1_700_000_000, app="google-www"),
        _sample(None, timestamp=1_700_000_001, app="youtube"),
    ]
    batch = _batch(samples)
    monitor = EncryptedFlowDriftMonitor(
        feature_names=(
            "mean_packet_bytes",
            "p95_iat_ms",
            "source_destination_byte_ratio",
            "packets_per_second",
        ),
        family_alpha=0.01,
        window_size=10,
        stat_size=3,
    )
    summary, next_index, last_timestamp = evaluate_quic_batches(
        [batch],
        period_name="W-2022-44",
        monitor=monitor,
        ppi_feature_names=PPI_NAMES,
        flowstat_feature_names=FLOW_NAMES,
        max_flows=2,
        sequence_start=0,
        previous_timestamp=None,
    )

    assert summary["flow_count"] == 2
    assert summary["unique_application_classes"] == 2
    assert summary["application_class_counts"] == {"google-www": 1, "youtube": 1}
    assert summary["drift_signal_counts_by_feature"] == {
        name: 0
        for name in (
            "mean_packet_bytes",
            "p95_iat_ms",
            "source_destination_byte_ratio",
            "packets_per_second",
        )
    }
    assert next_index == 2
    assert last_timestamp == 1_700_000_001.0
    assert "SRC_IP" not in summary
    assert "DST_IP" not in summary
    assert "QUIC_SNI" not in summary


def test_quic_batch_evaluator_rejects_non_chronological_input():
    batch = _batch([
        _sample(None, timestamp=1_700_000_001),
        _sample(None, timestamp=1_700_000_000),
    ])
    monitor = EncryptedFlowDriftMonitor(
        window_size=10,
        stat_size=3,
    )

    with pytest.raises(ValueError, match="not chronological"):
        evaluate_quic_batches(
            [batch],
            period_name="W-2022-44",
            monitor=monitor,
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
            max_flows=2,
            sequence_start=0,
            previous_timestamp=None,
        )


def test_dataset_experiment_uses_weekly_sequential_configs_and_never_persists_identifiers():
    dataset = _FakeDataset()
    dataset.batches = {
        "W-2022-44": [
            _batch([
                _sample(None, timestamp=1_700_000_000, app="google-www"),
                _sample(None, timestamp=1_700_000_001, app="youtube"),
            ])
        ],
        "W-2022-45": [
            _batch([
                _sample(
                    None,
                    timestamp=1_700_100_000,
                    app="google-www",
                    sizes=[800.0, 900.0, 1000.0],
                    iats=[0.0, 3.0, 4.0],
                ),
                _sample(
                    None,
                    timestamp=1_700_100_001,
                    app="youtube",
                    sizes=[800.0, 900.0, 1000.0],
                    iats=[0.0, 3.0, 4.0],
                ),
            ])
        ],
    }

    result = run_dataset_experiment(
        dataset,
        config_factory=_FakeDatasetConfig,
        fixed_apps_selection="FIXED",
        fixed_known_apps=dataset.available_classes,
        sequential_order="SEQUENTIAL",
        weeks=("W-2022-44", "W-2022-45"),
        max_flows_per_week=2,
        seed=42,
        family_alpha=0.01,
        window_size=10,
        stat_size=3,
    )

    assert result["dataset"]["dataset_doi"] == DATASET_DOI
    assert result["dataset"]["dataset_license"] is DATASET_LICENSE
    assert "MANUAL_REVIEW_REQUIRED" in result["dataset"]["dataset_license_status"]
    assert result["dataset"]["attack_labels_present"] is False
    assert result["dataset"]["ip_addresses_or_sni_written"] is False
    assert result["results"]["total_flows_processed"] == 4
    assert [row["period_name"] for row in result["results"]["weekly_observations"]] == [
        "W-2022-44",
        "W-2022-45",
    ]
    assert len(dataset.closed_train_datasets) == 2
    assert all(item.cleanup_calls == 1 for item in dataset.closed_train_datasets)
    for config in dataset.configs:
        assert config.kwargs["train_dataloader_order"] == "SEQUENTIAL"
        assert config.kwargs["apps_selection"] == "FIXED"
        assert config.kwargs["apps_selection_fixed_known"] == dataset.available_classes
        assert config.kwargs["apps_selection_fixed_unknown"] == []
        assert config.kwargs["return_other_fields"] is True
        assert config.kwargs["return_tensors"] is False
        assert config.kwargs["train_size"] == 2
        assert config.kwargs["need_val_set"] is False
        assert config.kwargs["need_test_set"] is False
    report_text = __import__("json").dumps(result)
    assert "198.51.100.7" not in report_text
    assert "203.0.113.8" not in report_text
    assert "private.example.invalid" not in report_text
    assert "flow-id-never-exported" not in report_text


def test_dataset_experiment_rejects_unknown_and_out_of_order_periods():
    dataset = _FakeDataset()
    with pytest.raises(ValueError, match="not available"):
        run_dataset_experiment(
            dataset,
            config_factory=_FakeDatasetConfig,
            fixed_apps_selection="FIXED",
            fixed_known_apps=dataset.available_classes,
            sequential_order="SEQUENTIAL",
            weeks=("W-2022-44", "unknown-week"),
            max_flows_per_week=10,
        )
    with pytest.raises(ValueError, match="chronological order"):
        run_dataset_experiment(
            dataset,
            config_factory=_FakeDatasetConfig,
            fixed_apps_selection="FIXED",
            fixed_known_apps=dataset.available_classes,
            sequential_order="SEQUENTIAL",
            weeks=("W-2022-45", "W-2022-44"),
            max_flows_per_week=10,
        )

def test_quic_flow_mean_uses_whole_flow_counters_not_first_30_packet_ppi():
    ppi = [
        [0.0, 2.0, 3.0],
        [1.0, -1.0, 1.0],
        [10.0, 10.0, 10.0],
    ]
    flowstats = [8_000.0, 2_000.0, 80.0, 20.0, 10.0, 3.0, 2.0, 0.03]
    features = derive_quic_flow_features(
        ppi,
        flowstats,
        ppi_feature_names=PPI_NAMES,
        flowstat_feature_names=FLOW_NAMES,
    )
    assert features["mean_packet_bytes"] == pytest.approx(100.0)
    assert features["packets_per_second"] == pytest.approx(10.0)


def test_quic_flow_feature_mapping_rejects_impossible_or_negative_counters():
    ppi = [
        [0.0, 10.0, 20.0],
        [1.0, -1.0, 1.0],
        [100.0, 200.0, 300.0],
    ]
    with pytest.raises(ValueError, match="non-negative"):
        derive_quic_flow_features(
            ppi,
            [-1.0, 100.0, 2.0, 1.0, 0.3, 3.0, 2.0, 0.03],
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
        )
    with pytest.raises(ValueError, match="PPI_LEN cannot exceed"):
        derive_quic_flow_features(
            ppi,
            [300.0, 100.0, 1.0, 1.0, 0.3, 3.0, 2.0, 0.03],
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
        )

def test_cached_quic22_reader_requires_rights_review_before_cache_access(tmp_path):
    with pytest.raises(PermissionError, match="Rights/License"):
        run_cached_experiment(tmp_path)

    # Once the reviewer gate is acknowledged, a missing cache still fails
    # closed before the optional DataZoo package is imported or any download
    # code can run.
    with pytest.raises(FileNotFoundError, match="No download was attempted"):
        run_cached_experiment(
            tmp_path,
            confirm_dataset_rights_review=True,
        )

def test_quic_flow_feature_mapping_rejects_fractional_ppi_len_and_negative_iat():
    ppi = [
        [0.0, -1.0, 20.0],
        [1.0, -1.0, 1.0],
        [100.0, 200.0, 300.0],
    ]
    with pytest.raises(ValueError, match="PPI_LEN must be a non-negative integer"):
        derive_quic_flow_features(
            ppi,
            [300.0, 100.0, 2.0, 1.0, 0.3, 2.5, 2.0, 0.03],
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
        )
    with pytest.raises(ValueError, match="inter-packet times must be non-negative"):
        derive_quic_flow_features(
            ppi,
            [300.0, 100.0, 2.0, 1.0, 0.3, 3.0, 2.0, 0.03],
            ppi_feature_names=PPI_NAMES,
            flowstat_feature_names=FLOW_NAMES,
        )

