from __future__ import annotations

import json
from pathlib import Path

import pytest

duckdb = pytest.importorskip("duckdb")

from eval.theia_e3_preflight import TABLES, inspect_dataset


def _write_parquet(connection, path: Path, query: str) -> None:
    target = str(path).replace("'", "''")
    connection.execute(f"COPY ({query}) TO '{target}' (FORMAT PARQUET)")


def _dataset(tmp_path: Path) -> Path:
    root = tmp_path / "theia"
    root.mkdir()
    connection = duckdb.connect(":memory:")
    try:
        _write_parquet(
            connection,
            root / "event_table.parquet",
            """
            SELECT * FROM (
                VALUES
                  ('proc_a', 1, 'EVENT_OPEN', 'file_a', 2, 'event-1', 1000),
                  ('proc_a', 1, 'EVENT_READ', 'file_a', 2, 'event-2', 2000)
            ) AS t(src_node, src_index_id, operation, dst_node, dst_index_id, event_uuid, timestamp_rec)
            """,
        )
        _write_parquet(
            connection,
            root / "file_node_table.parquet",
            "SELECT 'file_a' AS node_uuid, 'FILE' AS node_type",
        )
        _write_parquet(
            connection,
            root / "netflow_node_table.parquet",
            "SELECT 'flow_a' AS node_uuid, 'NETFLOW' AS node_type",
        )
        _write_parquet(
            connection,
            root / "process_node_table.parquet",
            "SELECT 'proc_a' AS node_uuid, 'PROCESS' AS node_type",
        )
        _write_parquet(
            connection,
            root / "reapr_edge_labels.parquet",
            """
            SELECT * FROM (
                VALUES ('event-1', 'malicious'), ('event-2', 'benign')
            ) AS t(event_uuid, label)
            """,
        )
        _write_parquet(
            connection,
            root / "reapr_node_labels.parquet",
            """
            SELECT * FROM (
                VALUES ('proc_a', 'malicious')
            ) AS t(node_uuid, label)
            """,
        )
    finally:
        connection.close()
    return root


def test_preflight_reports_event_schema_and_reapr_label_counts(tmp_path):
    root = _dataset(tmp_path)
    report = inspect_dataset(root)

    assert set(report["tables"]) == set(TABLES)
    assert report["summary"]["event_rows"] == 2
    assert report["summary"]["event_uuid_unique"] is True
    assert report["summary"]["event_uuid_nulls"] == 0
    assert report["summary"]["timestamp_nulls"] == 0
    assert report["summary"]["edge_label_rows"] == 2
    assert report["summary"]["node_label_rows"] == 1
    assert report["acceptance"]["preflight_only"] is True
    assert report["acceptance"]["model_trained"] is False
    assert report["tables"]["reapr_edge_labels.parquet"]["label_value_counts"]["label"] == [
        {"value": "benign", "records": 1},
        {"value": "malicious", "records": 1},
    ]


def test_preflight_rejects_missing_required_table(tmp_path):
    root = _dataset(tmp_path)
    (root / "reapr_edge_labels.parquet").unlink()
    with pytest.raises(ValueError, match="missing required tables"):
        inspect_dataset(root)


def test_preflight_rejects_event_schema_without_event_uuid(tmp_path):
    root = _dataset(tmp_path)
    connection = duckdb.connect(":memory:")
    try:
        _write_parquet(
            connection,
            root / "event_table.parquet",
            "SELECT 1 AS src_index_id, 2 AS dst_index_id, 'EVENT_OPEN' AS operation",
        )
    finally:
        connection.close()
    with pytest.raises(ValueError, match="event_table.parquet missing required columns"):
        inspect_dataset(root)


def test_metadata_report_does_not_include_raw_node_identifiers(tmp_path):
    root = _dataset(tmp_path)
    report = inspect_dataset(root)
    serialized = json.dumps(report)
    assert "proc_a" not in serialized
    assert "file_a" not in serialized
    assert "event-1" not in serialized
