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
                  ('proc_a', 1, 'EVENT_OPEN', 'file_a', 2, 'event-1', 1523386456000000000),
                  ('proc_a', 1, 'EVENT_READ', 'file_a', 2, 'event-2', 1523472000000000000),
                  ('proc_a', 1, 'EVENT_WRITE', 'file_a', 2, 'event-3', 1523553996000000000)
            ) AS t(src_node, src_index_id, operation, dst_node, dst_index_id, event_uuid, timestamp_rec)
            """,
        )
        _write_parquet(
            connection,
            root / "file_node_table.parquet",
            "SELECT 'file_a' AS node_uuid, 'file_a' AS hash_id, 2 AS index_id, NULL::VARCHAR AS path, 'FILE' AS node_type",
        )
        _write_parquet(
            connection,
            root / "netflow_node_table.parquet",
            "SELECT 'flow_a' AS node_uuid, 'flow_a' AS hash_id, 3 AS index_id, NULL::VARCHAR AS src_addr, NULL::BIGINT AS src_port, NULL::VARCHAR AS dst_addr, NULL::BIGINT AS dst_port, 'NETFLOW' AS node_type",
        )
        _write_parquet(
            connection,
            root / "process_node_table.parquet",
            "SELECT 'proc_a' AS node_uuid, 'proc_a' AS hash_id, 1 AS index_id, NULL::VARCHAR AS path, NULL::VARCHAR AS cmd, 'PROCESS' AS node_type",
        )
        _write_parquet(
            connection,
            root / "reapr_edge_labels.parquet",
            """
            SELECT * FROM (
                VALUES
                  ('chain-1', 'file_a', 'attack', 'event-1'),
                  ('chain-1', 'proc_a', 'contaminated', 'event-3')
            ) AS t(attack_chain, vertex_uuid, vertex_label, edge_uuid)
            """,
        )
        _write_parquet(
            connection,
            root / "reapr_node_labels.parquet",
            """
            SELECT * FROM (
                VALUES ('chain-1', 'proc_a', 'process-a', 'attack')
            ) AS t(attack_chain, uuid, process_name, label)
            """,
        )
    finally:
        connection.close()
    return root


def test_preflight_reports_event_schema_and_reapr_label_counts(tmp_path):
    root = _dataset(tmp_path)
    report = inspect_dataset(root)

    assert set(report["tables"]) == set(TABLES)
    assert report["summary"]["event_rows"] == 3
    assert report["summary"]["event_uuid_unique"] is True
    assert report["summary"]["event_uuid_nulls"] == 0
    assert report["summary"]["timestamp_nulls"] == 0
    assert report["summary"]["edge_label_rows"] == 2
    assert report["summary"]["node_label_rows"] == 1
    assert report["acceptance"]["preflight_only"] is True
    assert report["acceptance"]["model_trained"] is False
    assert report["tables"]["reapr_edge_labels.parquet"]["label_value_counts"]["vertex_label"] == [
        {"value": "attack", "records": 1},
        {"value": "contaminated", "records": 1},
    ]
    joins = report["label_join_integrity"]
    assert joins["edge_label_rows_matching_event_uuid"] == 2
    assert joins["edge_label_rows_matching_any_node_uuid"] == 2
    assert joins["node_label_rows_matching_process_node_uuid"] == 1
    assert joins["node_label_rows_matching_any_node_uuid"] == 1
    assert report["label_semantics"]["explicit_benign_edge_label_rows"] == 0
    assert report["label_semantics"]["explicit_benign_node_label_rows"] == 0
    assert report["summary"]["event_row_count_delta_vs_mirror_viewer"] > 0
    edge_chains = report["attack_chain_profiles"]["edge_labels"]
    assert edge_chains == [{
        "attack_chain": "chain-1",
        "label_rows": 2,
        "distinct_edge_uuids": 2,
        "matched_event_rows": 2,
        "unmatched_event_rows": 0,
        "distinct_matched_events": 2,
        "distinct_vertex_uuids": 2,
        "timestamp_rec_min": 1523386456000000000,
        "timestamp_rec_max": 1523553996000000000,
        "start_day_us_eastern": "2018-04-10",
        "end_day_us_eastern": "2018-04-12",
    }]
    assert report["attack_chain_profiles"]["node_labels"] == [{
        "attack_chain": "chain-1",
        "label_rows": 1,
        "distinct_node_uuids": 1,
    }]
    assert report["event_endpoint_resolution"]["both_endpoints_resolved_rows"] == 3
    assert report["event_endpoint_resolution"]["both_endpoints_resolved_percent"] == 100.0
    assert report["event_endpoint_hash_resolution"]["both_hashes_resolved_rows"] == 3
    assert report["node_index_identity"]["duplicate_index_id_rows_across_node_tables"] == 0
    assert report["semantic_field_coverage"]["process_nodes"]["path_completeness_percent"] == 0.0
    assert report["process_label_scoring_scope"]["distinct_attack_process_uuids"] == 1
    assert report["process_label_scoring_scope"]["unlabeled_process_node_count"] == 0
    assert report["temporal_split"]["timezone"] == "US/Eastern"
    assert report["temporal_split"]["t3_event_rows"] == 3
    assert report["temporal_split"]["validation_event_rows"] == 1
    assert report["temporal_split"]["train_event_rows"] == 1
    assert report["temporal_split"]["test_event_rows"] == 1
    assert report["t3_graph_scoring_scope"]["event_rows"] == 3
    assert report["t3_graph_scoring_scope"]["distinct_endpoint_index_ids"] == 2
    assert report["t3_graph_scoring_scope"]["distinct_process_nodes"] == 1
    assert report["t3_graph_scoring_scope"]["distinct_file_nodes"] == 1
    assert report["t3_graph_scoring_scope"]["distinct_netflow_nodes"] == 0
    assert report["t3_graph_scoring_scope"]["process_scoring_nodes"] == 1
    assert report["t3_graph_scoring_scope"]["attack_process_nodes"] == 1
    assert report["t3_graph_scoring_scope"]["attack_labels_outside_t3_process_graph"] == 0
    assert report["acceptance"]["t3_events_present"] is True
    assert report["acceptance"]["t3_endpoint_index_ids_resolve"] is True
    assert report["acceptance"]["all_attack_process_labels_in_t3_graph"] is True



def test_preflight_preserves_unmatched_and_duplicate_edge_label_rows(tmp_path):
    root = _dataset(tmp_path)
    connection = duckdb.connect(":memory:")
    try:
        _write_parquet(
            connection,
            root / "reapr_edge_labels.parquet",
            """
            SELECT * FROM (
                VALUES
                  ('chain-1', 'file_a', 'attack', 'event-1'),
                  ('chain-1', 'proc_a', 'contaminated', 'event-3'),
                  ('chain-1', 'file_a', 'attack', 'missing-event'),
                  ('chain-1', 'file_a', 'attack', 'event-1')
            ) AS t(attack_chain, vertex_uuid, vertex_label, edge_uuid)
            """,
        )
    finally:
        connection.close()

    report = inspect_dataset(root)
    joins = report["label_join_integrity"]
    assert joins["edge_label_rows"] == 4
    assert joins["edge_label_rows_matching_event_uuid"] == 3
    assert joins["distinct_matched_event_uuids"] == 2
    assert joins["distinct_edge_uuids"] == 3
    assert joins["edge_label_rows_matching_any_node_uuid"] == 4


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
    assert '"file_a"' not in serialized
    assert "event-1" not in serialized
