from __future__ import annotations

import pytest

duckdb = pytest.importorskip("duckdb")

from eval.theia_e3_allowlist_baseline import _day_bounds_ns, run_theia_allowlist_baseline


def _write_fixture(tmp_path):
    connection = duckdb.connect(":memory:")
    event_rows = []
    for day, ids in ((11, (1, 2)), (10, (3,)), (12, (4, 5)), (13, (6,))):
        start, _end = _day_bounds_ns(day)
        for index_id in ids:
            event_rows.append((index_id, None, start + 1_000_000_000))
    connection.execute(
        "CREATE TABLE events(src_index_id BIGINT, dst_index_id BIGINT, timestamp_rec BIGINT)"
    )
    connection.executemany("INSERT INTO events VALUES (?, ?, ?)", event_rows)
    connection.execute(
        "COPY events TO ? (FORMAT PARQUET)",
        [str(tmp_path / "event_table.parquet")],
    )

    connection.execute(
        """CREATE TABLE processes(
            node_uuid VARCHAR, index_id BIGINT, path VARCHAR, cmd VARCHAR
        )"""
    )
    processes = [
        ("process-1", 1, "/usr/bin/bash", "/usr/bin/bash -c init"),
        ("process-2", 2, "/usr/sbin/sshd", "/usr/sbin/sshd -D"),
        ("process-3", 3, "/tmp/validation", "/tmp/validation run"),
        ("process-4", 4, "/usr/bin/bash", "/usr/bin/bash -c attack"),
        ("process-5", 5, "/usr/bin/python", "/usr/bin/python /tmp/contaminated"),
        ("process-6", 6, "/usr/bin/curl", "/usr/bin/curl https://example.invalid"),
    ]
    connection.executemany("INSERT INTO processes VALUES (?, ?, ?, ?)", processes)
    connection.execute(
        "COPY processes TO ? (FORMAT PARQUET)",
        [str(tmp_path / "process_node_table.parquet")],
    )

    connection.execute(
        "CREATE TABLE labels(attack_chain VARCHAR, uuid VARCHAR, label VARCHAR)"
    )
    connection.executemany(
        "INSERT INTO labels VALUES (?, ?, ?)",
        [("chain-a", "process-4", "attack"), ("chain-b", "process-5", "contaminated")],
    )
    connection.execute(
        "COPY labels TO ? (FORMAT PARQUET)",
        [str(tmp_path / "reapr_node_labels.parquet")],
    )
    connection.close()


def test_canonical_t3_allowlist_excludes_contaminated_and_reports_fpr(tmp_path):
    _write_fixture(tmp_path)
    report = run_theia_allowlist_baseline(tmp_path)

    assert report["split"]["train_active_process_count"] == 2
    assert report["validation"]["active_process_count"] == 1
    assert report["split"]["test_active_process_count"] == 3
    assert report["split"]["test_contaminated_excluded"] == 1
    assert report["split"]["test_scoring_universe"] == 2
    assert report["split"]["test_attack_process_count"] == 1
    assert report["split"]["test_unlabelled_process_count_treated_as_benign"] == 1
    assert report["validation"]["used_for_training"] is False
    assert report["validation"]["used_for_threshold_tuning"] is False

    expected_counts = {"executable": (0, 1, 1, 0), "full": (1, 1, 0, 0)}
    for mode, expected in expected_counts.items():
        metrics = report["results"][mode]["metrics"]
        assert (metrics["tp"], metrics["fp"], metrics["fn"], metrics["tn"]) == expected
        assert metrics["false_positive_rate"] == 1.0


def test_rejects_unknown_process_label_values(tmp_path):
    _write_fixture(tmp_path)
    connection = duckdb.connect(":memory:")
    labels = tmp_path / "reapr_node_labels.parquet"
    connection.execute(
        "CREATE TABLE bad_labels(attack_chain VARCHAR, uuid VARCHAR, label VARCHAR)"
    )
    connection.executemany(
        "INSERT INTO bad_labels VALUES (?, ?, ?)",
        [
            ("chain-a", "process-4", "attack"),
            ("chain-b", "process-5", "contaminated"),
            ("chain-x", "process-6", "unknown"),
        ],
    )
    bad_labels_path = tmp_path / "bad-labels.parquet"
    connection.execute("COPY bad_labels TO ? (FORMAT PARQUET)", [str(bad_labels_path)])
    connection.close()
    labels.unlink()
    bad_labels_path.rename(labels)

    with pytest.raises(ValueError, match="unexpected REAPr process label values"):
        run_theia_allowlist_baseline(tmp_path)


def test_strict_chronological_protocol_orders_train_validation_test(tmp_path):
    _write_fixture(tmp_path)
    # Simulate a labelled attack in the earlier training window. The strict
    # sensitivity protocol must not let it seed the benign allowlist vocabulary.
    connection = duckdb.connect(":memory:")
    labels = tmp_path / "reapr_node_labels.parquet"
    connection.execute("CREATE TABLE labels(attack_chain VARCHAR, uuid VARCHAR, label VARCHAR)")
    connection.executemany(
        "INSERT INTO labels VALUES (?, ?, ?)",
        [
            ("chain-a", "process-3", "attack"),
            ("chain-b", "process-4", "attack"),
            ("chain-c", "process-5", "contaminated"),
        ],
    )
    connection.execute("COPY labels TO ? (FORMAT PARQUET)", [str(labels)])
    connection.close()

    report = run_theia_allowlist_baseline(tmp_path, protocol="strict_chronological")

    assert report["evaluation_protocol"] == "strict_chronological"
    assert report["split"]["train_days"] == ["2018-04-10"]
    assert report["split"]["validation_days"] == ["2018-04-11"]
    assert report["split"]["test_days"] == ["2018-04-12", "2018-04-13"]
    assert report["split"]["strict_train_before_validation"] is True
    assert report["validation"]["used_for_training"] is False
    assert report["validation"]["used_for_threshold_tuning"] is False
    assert report["split"]["train_vocabulary_process_count"] == 0
    assert report["split"]["labelled_train_nodes_excluded_from_vocabulary"] == 1


def test_rejects_unknown_evaluation_protocol(tmp_path):
    with pytest.raises(ValueError, match="protocol must be canonical"):
        run_theia_allowlist_baseline(tmp_path, protocol="not-a-protocol")
