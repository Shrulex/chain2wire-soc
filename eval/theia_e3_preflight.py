"""Metadata-only preflight for the pinned DARPA TC E3 THEIA / REAPr dataset.

This command verifies table presence and structural compatibility. It does not
train a model, assign new labels, or claim detection effectiveness.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any

DATASET_ID = "alafage/darpa_tc_e3_theia"
DATASET_REVISION = "690e8889c36429db1f62da22ec7ac06254d76e6a"
TABLES = (
    "event_table.parquet",
    "file_node_table.parquet",
    "netflow_node_table.parquet",
    "process_node_table.parquet",
    "reapr_edge_labels.parquet",
    "reapr_node_labels.parquet",
)
REQUIRED_EVENT_COLUMNS = {
    "src_node",
    "src_index_id",
    "operation",
    "dst_node",
    "dst_index_id",
    "event_uuid",
    "timestamp_rec",
}
REQUIRED_TABLE_COLUMNS = {
    "event_table.parquet": REQUIRED_EVENT_COLUMNS,
    "process_node_table.parquet": {"node_uuid", "hash_id", "index_id", "path", "cmd"},
    "file_node_table.parquet": {"node_uuid", "hash_id", "index_id", "path"},
    "netflow_node_table.parquet": {"node_uuid", "hash_id", "index_id", "src_addr", "src_port", "dst_addr", "dst_port"},
    "reapr_edge_labels.parquet": {"attack_chain", "vertex_uuid", "vertex_label", "edge_uuid"},
    "reapr_node_labels.parquet": {"attack_chain", "uuid", "process_name", "label"},
}


def _eastern_day(timestamp_ns: int | None) -> str | None:
    if timestamp_ns is None:
        return None
    return (
        datetime.fromtimestamp(timestamp_ns / 1_000_000_000, timezone.utc)
        .astimezone(ZoneInfo("US/Eastern"))
        .date()
        .isoformat()
    )


def _duckdb():
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError(
            "DuckDB is required for THEIA E3 preflight; install duckdb"
        ) from exc
    return duckdb


def inspect_dataset(dataset_dir: Path) -> dict[str, Any]:
    duckdb = _duckdb()
    missing = [name for name in TABLES if not (dataset_dir / name).is_file()]
    if missing:
        raise ValueError(f"THEIA E3 dataset is missing required tables: {missing}")

    connection = duckdb.connect(database=":memory:")
    try:
        tables: dict[str, Any] = {}
        for name in TABLES:
            path = (dataset_dir / name).resolve()
            describe = connection.execute(
                "DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]
            ).fetchall()
            columns = [
                {"name": row[0], "type": row[1], "nullable": row[2]}
                for row in describe
            ]
            column_names = {column["name"] for column in columns}
            missing_columns = sorted(REQUIRED_TABLE_COLUMNS[name] - column_names)
            if missing_columns:
                raise ValueError(f"{name} missing required columns: {missing_columns}")
            row_count = connection.execute(
                "SELECT COUNT(*) FROM read_parquet(?)", [str(path)]
            ).fetchone()[0]
            entry: dict[str, Any] = {
                "row_count": int(row_count),
                "columns": columns,
            }
            if name == "event_table.parquet":
                missing_columns = sorted(REQUIRED_EVENT_COLUMNS - column_names)
                if missing_columns:
                    raise ValueError(
                        f"event_table.parquet missing required columns: {missing_columns}"
                    )
                stats = connection.execute(
                    """
                    SELECT
                        COUNT(DISTINCT event_uuid),
                        COUNT(*) FILTER (WHERE event_uuid IS NULL),
                        COUNT(*) FILTER (WHERE timestamp_rec IS NULL),
                        MIN(timestamp_rec),
                        MAX(timestamp_rec)
                    FROM read_parquet(?)
                    """,
                    [str(path)],
                ).fetchone()
                entry["event_integrity"] = {
                    "distinct_event_uuid_count": int(stats[0]),
                    "null_event_uuid_count": int(stats[1]),
                    "null_timestamp_count": int(stats[2]),
                    "timestamp_rec_min": int(stats[3]) if stats[3] is not None else None,
                    "timestamp_rec_max": int(stats[4]) if stats[4] is not None else None,
                }
                operations = connection.execute(
                    """
                    SELECT operation, COUNT(*) AS records
                    FROM read_parquet(?)
                    GROUP BY operation
                    ORDER BY records DESC, operation
                    """,
                    [str(path)],
                ).fetchall()
                entry["operation_counts"] = [
                    {"operation": str(operation), "records": int(count)}
                    for operation, count in operations
                ]
            label_columns = [
                column["name"]
                for column in columns
                if "label" in column["name"].lower()
                or column["name"].lower() in {"class", "is_malicious", "attack"}
            ]
            if label_columns:
                entry["label_value_counts"] = {}
                for column_name in label_columns:
                    # Column identifiers originate from DESCRIBE output; quote
                    # identifiers and bind only the file path.
                    quoted = '"' + column_name.replace('"', '""') + '"'
                    values = connection.execute(
                        f"""
                        SELECT {quoted}, COUNT(*)
                        FROM read_parquet(?)
                        GROUP BY {quoted}
                        ORDER BY COUNT(*) DESC, {quoted}
                        LIMIT 100
                        """,
                        [str(path)],
                    ).fetchall()
                    entry["label_value_counts"][column_name] = [
                        {"value": str(value), "records": int(count)}
                        for value, count in values
                    ]
            tables[name] = entry

        event_path = str((dataset_dir / "event_table.parquet").resolve())
        file_path = str((dataset_dir / "file_node_table.parquet").resolve())
        netflow_path = str((dataset_dir / "netflow_node_table.parquet").resolve())
        process_path = str((dataset_dir / "process_node_table.parquet").resolve())
        edge_path = str((dataset_dir / "reapr_edge_labels.parquet").resolve())
        node_path = str((dataset_dir / "reapr_node_labels.parquet").resolve())

        edge_event = connection.execute(
            """
            SELECT
                COUNT(*),
                COUNT(*) FILTER (WHERE e.event_uuid IS NOT NULL),
                COUNT(DISTINCT e.event_uuid),
                COUNT(DISTINCT l.edge_uuid)
            FROM read_parquet(?) AS l
            LEFT JOIN read_parquet(?) AS e ON l.edge_uuid = e.event_uuid
            """,
            [edge_path, event_path],
        ).fetchone()
        edge_vertex = connection.execute(
            """
            WITH all_nodes AS (
                SELECT node_uuid FROM read_parquet(?)
                UNION
                SELECT node_uuid FROM read_parquet(?)
                UNION
                SELECT node_uuid FROM read_parquet(?)
            )
            SELECT
                COUNT(*),
                COUNT(*) FILTER (WHERE n.node_uuid IS NOT NULL),
                COUNT(DISTINCT l.vertex_uuid)
            FROM read_parquet(?) AS l
            LEFT JOIN all_nodes AS n ON l.vertex_uuid = n.node_uuid
            """,
            [file_path, netflow_path, process_path, edge_path],
        ).fetchone()
        node_join = connection.execute(
            """
            WITH all_nodes AS (
                SELECT node_uuid FROM read_parquet(?)
                UNION
                SELECT node_uuid FROM read_parquet(?)
                UNION
                SELECT node_uuid FROM read_parquet(?)
            )
            SELECT
                COUNT(*),
                COUNT(*) FILTER (WHERE p.node_uuid IS NOT NULL),
                COUNT(*) FILTER (WHERE n.node_uuid IS NOT NULL),
                COUNT(DISTINCT l.uuid)
            FROM read_parquet(?) AS l
            LEFT JOIN read_parquet(?) AS p ON l.uuid = p.node_uuid
            LEFT JOIN all_nodes AS n ON l.uuid = n.node_uuid
            """,
            [file_path, netflow_path, process_path, node_path, process_path],
        ).fetchone()
        label_join_integrity = {
            "edge_label_rows": int(edge_event[0]),
            "edge_label_rows_matching_event_uuid": int(edge_event[1]),
            "distinct_matched_event_uuids": int(edge_event[2]),
            "distinct_edge_uuids": int(edge_event[3]),
            "edge_label_rows_matching_any_node_uuid": int(edge_vertex[1]),
            "distinct_edge_vertex_uuids": int(edge_vertex[2]),
            "node_label_rows": int(node_join[0]),
            "node_label_rows_matching_process_node_uuid": int(node_join[1]),
            "node_label_rows_matching_any_node_uuid": int(node_join[2]),
            "distinct_node_label_uuids": int(node_join[3]),
        }
        edge_chain_rows = connection.execute(
            """
            SELECT
                l.attack_chain,
                COUNT(*) AS label_rows,
                COUNT(DISTINCT l.edge_uuid) AS distinct_edge_uuids,
                COUNT(*) FILTER (WHERE e.event_uuid IS NOT NULL) AS matched_event_rows,
                COUNT(*) FILTER (WHERE e.event_uuid IS NULL) AS unmatched_event_rows,
                COUNT(DISTINCT e.event_uuid) AS distinct_matched_events,
                COUNT(DISTINCT l.vertex_uuid) AS distinct_vertex_uuids,
                MIN(e.timestamp_rec) AS timestamp_rec_min,
                MAX(e.timestamp_rec) AS timestamp_rec_max
            FROM read_parquet(?) AS l
            LEFT JOIN read_parquet(?) AS e ON l.edge_uuid = e.event_uuid
            GROUP BY l.attack_chain
            ORDER BY l.attack_chain
            """,
            [edge_path, event_path],
        ).fetchall()
        node_chain_rows = connection.execute(
            """
            SELECT
                attack_chain,
                COUNT(*) AS label_rows,
                COUNT(DISTINCT uuid) AS distinct_node_uuids
            FROM read_parquet(?)
            GROUP BY attack_chain
            ORDER BY attack_chain
            """,
            [node_path],
        ).fetchall()
        attack_chain_profiles = {
            "edge_labels": [
                {
                    "attack_chain": str(row[0]),
                    "label_rows": int(row[1]),
                    "distinct_edge_uuids": int(row[2]),
                    "matched_event_rows": int(row[3]),
                    "unmatched_event_rows": int(row[4]),
                    "distinct_matched_events": int(row[5]),
                    "distinct_vertex_uuids": int(row[6]),
                    "timestamp_rec_min": int(row[7]) if row[7] is not None else None,
                    "timestamp_rec_max": int(row[8]) if row[8] is not None else None,
                    "start_day_us_eastern": _eastern_day(int(row[7])) if row[7] is not None else None,
                    "end_day_us_eastern": _eastern_day(int(row[8])) if row[8] is not None else None,
                }
                for row in edge_chain_rows
            ],
            "node_labels": [
                {
                    "attack_chain": str(row[0]),
                    "label_rows": int(row[1]),
                    "distinct_node_uuids": int(row[2]),
                }
                for row in node_chain_rows
            ],
        }
        daily_rows = connection.execute(
            """
            SELECT
                CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE) AS eastern_day,
                COUNT(*) AS event_rows
            FROM read_parquet(?)
            GROUP BY eastern_day
            ORDER BY eastern_day
            """,
            [event_path],
        ).fetchall()
        daily_event_counts = [
            {"day_us_eastern": str(row[0]), "event_rows": int(row[1])}
            for row in daily_rows
        ]
        daily_lookup = {row["day_us_eastern"]: row["event_rows"] for row in daily_event_counts}
        t3_event_rows = sum(
            count for day, count in daily_lookup.items()
            if "2018-04-10" <= day < "2018-04-14"
        )
        temporal_split = {
            "timezone": "US/Eastern",
            "timestamp_rec_unit": "nanoseconds since Unix epoch",
            "t3_start_inclusive": "2018-04-10",
            "t3_end_exclusive": "2018-04-14",
            "train_days": ["2018-04-11"],
            "validation_days": ["2018-04-10"],
            "test_days": ["2018-04-12", "2018-04-13"],
            "daily_event_counts": daily_event_counts,
            "t3_event_rows": t3_event_rows,
            "train_event_rows": daily_lookup.get("2018-04-11", 0),
            "validation_event_rows": daily_lookup.get("2018-04-10", 0),
            "test_event_rows": sum(daily_lookup.get(day, 0) for day in ("2018-04-12", "2018-04-13")),
            "pre_t3_event_rows": sum(count for day, count in daily_lookup.items() if day < "2018-04-10"),
            "post_t3_event_rows": sum(count for day, count in daily_lookup.items() if day >= "2018-04-14"),
            "split_source": "Theseus NDSS 2027 THEIA_E3 canonical config",
        }
        endpoint_resolution = connection.execute(
            """
            WITH all_nodes AS (
                SELECT index_id FROM read_parquet(?)
                UNION
                SELECT index_id FROM read_parquet(?)
                UNION
                SELECT index_id FROM read_parquet(?)
            )
            SELECT
                COUNT(*),
                COUNT(*) FILTER (WHERE s.index_id IS NOT NULL),
                COUNT(*) FILTER (WHERE d.index_id IS NOT NULL),
                COUNT(*) FILTER (WHERE s.index_id IS NOT NULL AND d.index_id IS NOT NULL),
                COUNT(*) FILTER (WHERE e.src_index_id IS NULL),
                COUNT(*) FILTER (WHERE e.dst_index_id IS NULL)
            FROM read_parquet(?) AS e
            LEFT JOIN all_nodes AS s ON e.src_index_id = s.index_id
            LEFT JOIN all_nodes AS d ON e.dst_index_id = d.index_id
            """,
            [process_path, file_path, netflow_path, event_path],
        ).fetchone()
        endpoint_hash_resolution = connection.execute(
            """
            WITH all_hashes AS (
                SELECT hash_id FROM read_parquet(?)
                UNION
                SELECT hash_id FROM read_parquet(?)
                UNION
                SELECT hash_id FROM read_parquet(?)
            )
            SELECT
                COUNT(*),
                COUNT(*) FILTER (WHERE s.hash_id IS NOT NULL),
                COUNT(*) FILTER (WHERE d.hash_id IS NOT NULL),
                COUNT(*) FILTER (WHERE s.hash_id IS NOT NULL AND d.hash_id IS NOT NULL)
            FROM read_parquet(?) AS e
            LEFT JOIN all_hashes AS s ON e.src_node = s.hash_id
            LEFT JOIN all_hashes AS d ON e.dst_node = d.hash_id
            """,
            [process_path, file_path, netflow_path, event_path],
        ).fetchone()
        index_identity_counts = connection.execute(
            """
            WITH all_indexes AS (
                SELECT index_id FROM read_parquet(?)
                UNION ALL
                SELECT index_id FROM read_parquet(?)
                UNION ALL
                SELECT index_id FROM read_parquet(?)
            )
            SELECT COUNT(*), COUNT(DISTINCT index_id)
            FROM all_indexes
            WHERE index_id IS NOT NULL
            """,
            [process_path, file_path, netflow_path],
        ).fetchone()
        semantic_coverage = {
            "process_nodes": connection.execute(
                """
                SELECT COUNT(*),
                    COUNT(*) FILTER (WHERE path IS NOT NULL AND TRIM(path) <> ''),
                    COUNT(*) FILTER (WHERE cmd IS NOT NULL AND TRIM(cmd) <> '')
                FROM read_parquet(?)
                """,
                [process_path],
            ).fetchone(),
            "file_nodes": connection.execute(
                """
                SELECT COUNT(*),
                    COUNT(*) FILTER (WHERE path IS NOT NULL AND TRIM(path) <> '')
                FROM read_parquet(?)
                """,
                [file_path],
            ).fetchone(),
            "netflow_nodes": connection.execute(
                """
                SELECT COUNT(*),
                    COUNT(*) FILTER (
                        WHERE src_addr IS NOT NULL AND TRIM(src_addr) <> ''
                          AND src_port IS NOT NULL
                          AND dst_addr IS NOT NULL AND TRIM(dst_addr) <> ''
                          AND dst_port IS NOT NULL
                    )
                FROM read_parquet(?)
                """,
                [netflow_path],
            ).fetchone(),
        }
        process_label_scope = connection.execute(
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT uuid),
                COUNT(DISTINCT CASE WHEN LOWER(label) = 'attack' THEN uuid END),
                COUNT(DISTINCT CASE WHEN LOWER(label) = 'contaminated' THEN uuid END),
                COUNT(DISTINCT CASE WHEN LOWER(label) = 'attack' AND uuid IN (
                    SELECT uuid FROM read_parquet(?) WHERE LOWER(label) = 'contaminated'
                ) THEN uuid END)
            FROM read_parquet(?)
            """,
            [node_path, node_path],
        ).fetchone()
        t3_graph_counts = connection.execute(
            """
            WITH t3_events AS (
                SELECT src_index_id, dst_index_id
                FROM read_parquet(?)
                WHERE CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      >= DATE '2018-04-10'
                  AND CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      < DATE '2018-04-14'
            ),
            t3_endpoint_ids AS (
                SELECT src_index_id AS index_id FROM t3_events WHERE src_index_id IS NOT NULL
                UNION
                SELECT dst_index_id AS index_id FROM t3_events WHERE dst_index_id IS NOT NULL
            ),
            all_nodes AS (
                SELECT 'process' AS node_type, node_uuid, index_id FROM read_parquet(?)
                UNION ALL
                SELECT 'file' AS node_type, node_uuid, index_id FROM read_parquet(?)
                UNION ALL
                SELECT 'netflow' AS node_type, node_uuid, index_id FROM read_parquet(?)
            )
            SELECT
                (SELECT COUNT(*) FROM t3_events),
                (SELECT COUNT(DISTINCT index_id) FROM t3_endpoint_ids),
                (SELECT COUNT(DISTINCT n.node_uuid) FROM all_nodes n JOIN t3_endpoint_ids t USING (index_id) WHERE n.node_type = 'process'),
                (SELECT COUNT(DISTINCT n.node_uuid) FROM all_nodes n JOIN t3_endpoint_ids t USING (index_id) WHERE n.node_type = 'file'),
                (SELECT COUNT(DISTINCT n.node_uuid) FROM all_nodes n JOIN t3_endpoint_ids t USING (index_id) WHERE n.node_type = 'netflow'),
                (SELECT COUNT(DISTINCT t.index_id) FROM t3_endpoint_ids t LEFT JOIN all_nodes n USING (index_id) WHERE n.index_id IS NULL)
            """,
            [event_path, process_path, file_path, netflow_path],
        ).fetchone()
        t3_process_label_counts = connection.execute(
            """
            WITH t3_events AS (
                SELECT src_index_id, dst_index_id
                FROM read_parquet(?)
                WHERE CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      >= DATE '2018-04-10'
                  AND CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      < DATE '2018-04-14'
            ),
            t3_endpoint_ids AS (
                SELECT src_index_id AS index_id FROM t3_events WHERE src_index_id IS NOT NULL
                UNION
                SELECT dst_index_id AS index_id FROM t3_events WHERE dst_index_id IS NOT NULL
            ),
            t3_process_nodes AS (
                SELECT DISTINCT p.node_uuid
                FROM read_parquet(?) p
                JOIN t3_endpoint_ids t USING (index_id)
            )
            SELECT
                COUNT(DISTINCT p.node_uuid),
                COUNT(DISTINCT CASE WHEN LOWER(l.label) = 'attack' THEN p.node_uuid END),
                COUNT(DISTINCT CASE WHEN LOWER(l.label) = 'contaminated' THEN p.node_uuid END),
                COUNT(DISTINCT CASE WHEN l.uuid IS NULL THEN p.node_uuid END),
                COUNT(*) FILTER (WHERE l.uuid IS NOT NULL),
                COUNT(DISTINCT CASE WHEN LOWER(l.label) = 'attack' AND l.uuid IS NOT NULL THEN p.node_uuid END)
            FROM t3_process_nodes p
            LEFT JOIN read_parquet(?) l ON p.node_uuid = l.uuid
            """,
            [event_path, process_path, node_path],
        ).fetchone()
        t3_attack_labels_outside = connection.execute(
            """
            WITH t3_events AS (
                SELECT src_index_id, dst_index_id
                FROM read_parquet(?)
                WHERE CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      >= DATE '2018-04-10'
                  AND CAST(to_timestamp(timestamp_rec / 1000000000.0) - INTERVAL '4 hours' AS DATE)
                      < DATE '2018-04-14'
            ),
            t3_endpoint_ids AS (
                SELECT src_index_id AS index_id FROM t3_events WHERE src_index_id IS NOT NULL
                UNION
                SELECT dst_index_id AS index_id FROM t3_events WHERE dst_index_id IS NOT NULL
            ),
            t3_process_nodes AS (
                SELECT DISTINCT p.node_uuid
                FROM read_parquet(?) p
                JOIN t3_endpoint_ids t USING (index_id)
            )
            SELECT COUNT(DISTINCT l.uuid)
            FROM read_parquet(?) l
            WHERE LOWER(l.label) = 'attack'
              AND NOT EXISTS (SELECT 1 FROM t3_process_nodes p WHERE p.node_uuid = l.uuid)
            """,
            [event_path, process_path, node_path],
        ).fetchone()[0]
        process_node_rows = int(tables["process_node_table.parquet"]["row_count"])
        process_label_scope_report = {
            "process_node_rows": process_node_rows,
            "label_rows": int(process_label_scope[0]),
            "distinct_labeled_process_uuids": int(process_label_scope[1]),
            "distinct_attack_process_uuids": int(process_label_scope[2]),
            "distinct_contaminated_process_uuids": int(process_label_scope[3]),
            "attack_contaminated_overlap_uuids": int(process_label_scope[4]),
            "unlabeled_process_node_count": process_node_rows - int(process_label_scope[1]),
            "scoring_scope": "process nodes only",
            "contaminated_nodes": "excluded from scoring",
            "file_and_netflow_nodes": "available for graph message passing; not scored",
            "unlabeled_process_node_interpretation": "benign only under audited REAPr E3 protocol after T3/artifact filtering",
        }
        t3_graph_report = {
            "event_rows": int(t3_graph_counts[0]),
            "distinct_endpoint_index_ids": int(t3_graph_counts[1]),
            "distinct_process_nodes": int(t3_graph_counts[2]),
            "distinct_file_nodes": int(t3_graph_counts[3]),
            "distinct_netflow_nodes": int(t3_graph_counts[4]),
            "unresolved_endpoint_index_ids": int(t3_graph_counts[5]),
            "process_scoring_nodes": int(t3_process_label_counts[0]),
            "attack_process_nodes": int(t3_process_label_counts[1]),
            "contaminated_process_nodes_excluded": int(t3_process_label_counts[2]),
            "unlabeled_process_nodes_benign_under_audited_protocol": int(t3_process_label_counts[3]),
            "matched_process_label_rows": int(t3_process_label_counts[4]),
            "attack_process_nodes_matched": int(t3_process_label_counts[5]),
            "attack_labels_outside_t3_process_graph": int(t3_attack_labels_outside),
        }
    finally:
        connection.close()

    edge_labels = tables["reapr_edge_labels.parquet"]
    node_labels = tables["reapr_node_labels.parquet"]
    event_table = tables["event_table.parquet"]
    event_rows = event_table["row_count"]
    mirror_viewer_rows = 45964570
    edge_label_values = edge_labels.get("label_value_counts", {}).get("vertex_label", [])
    node_label_values = node_labels.get("label_value_counts", {}).get("label", [])
    explicitly_benign_values = {"benign", "normal", "clean"}
    explicit_benign_edge_rows = sum(
        item["records"] for item in edge_label_values
        if item["value"].strip().lower() in explicitly_benign_values
    )
    explicit_benign_node_rows = sum(
        item["records"] for item in node_label_values
        if item["value"].strip().lower() in explicitly_benign_values
    )
    return {
        "dataset": {
            "id": DATASET_ID,
            "revision": DATASET_REVISION,
            "source": "DARPA Transparent Computing Engagement 3, THEIA",
            "source_release_license": "public domain (DARPA E3 release)",
            "mirror_license": "CC0-1.0 (Hugging Face dataset card)",
            "label_provenance": "REAPr edge and node labels",
            "label_citation": (
                "Liu et al., What We Talk About When We Talk About Logs: "
                "Understanding the Effects of Dataset Quality on Endpoint "
                "Threat Detection Research, IEEE Symposium on Security and "
                "Privacy, 2025, DOI 10.1109/SP61157.2025.00112"
            ),
            "evaluation_protocol_reference": (
                "Guerra et al., How Benchmarks and Evaluation Protocols Shape "
                "Conclusions in Provenance-Based Intrusion Detection, NDSS 2027 "
                "accepted preprint, DOI 10.14722/ndss.2027.230448"
            ),
            "evaluation_reference_implementation": "https://github.com/lorenzo9uerra/theseus",
        },
        "tables": tables,
        "label_join_integrity": label_join_integrity,
        "attack_chain_profiles": attack_chain_profiles,
        "temporal_split": temporal_split,
        "event_endpoint_resolution": {
            "join_key": "src_index_id/dst_index_id -> node_table.index_id (Theseus-compatible)",
            "event_rows": int(endpoint_resolution[0]),
            "source_endpoint_rows_resolved": int(endpoint_resolution[1]),
            "destination_endpoint_rows_resolved": int(endpoint_resolution[2]),
            "both_endpoints_resolved_rows": int(endpoint_resolution[3]),
            "null_source_endpoint_rows": int(endpoint_resolution[4]),
            "null_destination_endpoint_rows": int(endpoint_resolution[5]),
            "both_endpoints_resolved_percent": round(
                100.0 * int(endpoint_resolution[3]) / max(1, int(endpoint_resolution[0])), 4
            ),
        },
        "event_endpoint_hash_resolution": {
            "join_key": "src_node/dst_node -> node_table.hash_id",
            "event_rows": int(endpoint_hash_resolution[0]),
            "source_hash_rows_resolved": int(endpoint_hash_resolution[1]),
            "destination_hash_rows_resolved": int(endpoint_hash_resolution[2]),
            "both_hashes_resolved_rows": int(endpoint_hash_resolution[3]),
            "both_hashes_resolved_percent": round(
                100.0 * int(endpoint_hash_resolution[3]) / max(1, int(endpoint_hash_resolution[0])), 4
            ),
        },
        "node_index_identity": {
            "non_null_index_ids_across_node_tables": int(index_identity_counts[0]),
            "distinct_index_ids_across_node_tables": int(index_identity_counts[1]),
            "duplicate_index_id_rows_across_node_tables": int(index_identity_counts[0]) - int(index_identity_counts[1]),
        },
        "semantic_field_coverage": {
            "process_nodes": {
                "rows": int(semantic_coverage["process_nodes"][0]),
                "path_present": int(semantic_coverage["process_nodes"][1]),
                "cmd_present": int(semantic_coverage["process_nodes"][2]),
                "path_completeness_percent": round(
                    100.0 * int(semantic_coverage["process_nodes"][1]) / max(1, int(semantic_coverage["process_nodes"][0])), 4
                ),
                "cmd_completeness_percent": round(
                    100.0 * int(semantic_coverage["process_nodes"][2]) / max(1, int(semantic_coverage["process_nodes"][0])), 4
                ),
            },
            "file_nodes": {
                "rows": int(semantic_coverage["file_nodes"][0]),
                "path_present": int(semantic_coverage["file_nodes"][1]),
                "path_completeness_percent": round(
                    100.0 * int(semantic_coverage["file_nodes"][1]) / max(1, int(semantic_coverage["file_nodes"][0])), 4
                ),
            },
            "netflow_nodes": {
                "rows": int(semantic_coverage["netflow_nodes"][0]),
                "complete_flow_endpoints": int(semantic_coverage["netflow_nodes"][1]),
                "complete_flow_completeness_percent": round(
                    100.0 * int(semantic_coverage["netflow_nodes"][1]) / max(1, int(semantic_coverage["netflow_nodes"][0])), 4
                ),
            },
        },
        "process_label_scoring_scope": process_label_scope_report,
        "t3_graph_scoring_scope": t3_graph_report,
        "label_semantics": {
            "edge_label_values": edge_label_values,
            "node_label_values": node_label_values,
            "explicit_benign_edge_label_rows": explicit_benign_edge_rows,
            "explicit_benign_node_label_rows": explicit_benign_node_rows,
            "unlabeled_process_nodes": "benign only under audited REAPr E3 protocol after T3 and artifact filtering",
            "file_and_netflow_nodes": "message-passing context only; excluded from scoring",
            "contaminated_process_nodes": "excluded from scoring",
            "unlabeled_events_must_not_be_treated_as_benign": True,
        },
        "summary": {
            "event_rows": event_rows,
            "mirror_viewer_reported_event_rows": mirror_viewer_rows,
            "event_row_count_delta_vs_mirror_viewer": mirror_viewer_rows - event_rows,
            "pinned_file_matches_mirror_viewer_row_count": event_rows == mirror_viewer_rows,
            "edge_label_rows": edge_labels["row_count"],
            "node_label_rows": node_labels["row_count"],
            "event_uuid_unique": (
                event_table["event_integrity"]["distinct_event_uuid_count"]
                == event_table["row_count"]
            ),
            "event_uuid_nulls": event_table["event_integrity"]["null_event_uuid_count"],
            "timestamp_nulls": event_table["event_integrity"]["null_timestamp_count"],
            "t3_event_rows": temporal_split["t3_event_rows"],
            "train_event_rows": temporal_split["train_event_rows"],
            "validation_event_rows": temporal_split["validation_event_rows"],
            "test_event_rows": temporal_split["test_event_rows"],
            "t3_process_nodes": t3_graph_report["distinct_process_nodes"],
            "t3_attack_process_nodes": t3_graph_report["attack_process_nodes"],
            "t3_unlabeled_process_nodes": t3_graph_report["unlabeled_process_nodes_benign_under_audited_protocol"],
            "t3_file_nodes": t3_graph_report["distinct_file_nodes"],
            "t3_netflow_nodes": t3_graph_report["distinct_netflow_nodes"],
            "both_index_id_endpoints_resolved_percent": round(
                100.0 * int(endpoint_resolution[3]) / max(1, int(endpoint_resolution[0])), 4
            ),
            "both_hash_endpoints_resolved_percent": round(
                100.0 * int(endpoint_hash_resolution[3]) / max(1, int(endpoint_hash_resolution[0])), 4
            ),
        },
        "acceptance": {
            "required_tables_present": True,
            "event_schema_valid": True,
            "edge_labels_present": edge_labels["row_count"] > 0,
            "node_labels_present": node_labels["row_count"] > 0,
            "t3_events_present": temporal_split["t3_event_rows"] > 0,
            "process_label_uuids_resolve_to_process_nodes": (
                label_join_integrity["node_label_rows_matching_process_node_uuid"]
                == label_join_integrity["node_label_rows"]
            ),
            "attack_contaminated_label_overlap_absent": (
                process_label_scope_report["attack_contaminated_overlap_uuids"] == 0
            ),
            "t3_endpoint_index_ids_resolve": t3_graph_report["unresolved_endpoint_index_ids"] == 0,
            "all_attack_process_labels_in_t3_graph": (
                t3_graph_report["attack_labels_outside_t3_process_graph"] == 0
            ),
            "preflight_only": True,
            "model_trained": False,
            "detection_effectiveness_established": False,
        },
        "limitations": [
            "This is a metadata/schema preflight, not a detection experiment.",
            "REAPr labels must be identified by name and cited in research outputs.",
            "Do not assume every source event is independently adjudicated or complete.",
            "The Hugging Face viewer reports 45,964,570 rows while the pinned event_table.parquet contains 44,408,090; investigate this 1,556,480-row discrepancy against the official Theseus processed archive before publication.",
            "Use only the stable T3 slice (US/Eastern, 10–14 April 2018) and the canonical train/validation/test split; do not train on T1/T2.",
            "Primary scoring is process-level: attack processes are positive, contaminated processes are excluded, and file/netflow nodes are context only.",
            "Unlabelled process nodes may be treated as benign only under the audited REAPr E3 scoring protocol after T3/artifact filtering; unlabelled events and non-process nodes are not benign labels.",
            "The official benchmark protocol requires an executable/path allowlist baseline, validation-only AP checkpoint selection, benign-validation threshold calibration, and multiple seeds.",
            "Do not mix THEIA identifiers with CAM-LDS, LANL or other dataset identities.",
            "Chronological and attack-chain splits must be built before model evaluation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect_dataset(args.dataset_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"metadata-only report written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
