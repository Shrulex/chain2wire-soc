"""Metadata-only preflight for the pinned DARPA TC E3 THEIA / REAPr dataset.

This command verifies table presence and structural compatibility. It does not
train a model, assign new labels, or claim detection effectiveness.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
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
    finally:
        connection.close()

    edge_labels = tables["reapr_edge_labels.parquet"]
    node_labels = tables["reapr_node_labels.parquet"]
    event_table = tables["event_table.parquet"]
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
        },
        "tables": tables,
        "summary": {
            "event_rows": event_table["row_count"],
            "edge_label_rows": edge_labels["row_count"],
            "node_label_rows": node_labels["row_count"],
            "event_uuid_unique": (
                event_table["event_integrity"]["distinct_event_uuid_count"]
                == event_table["row_count"]
            ),
            "event_uuid_nulls": event_table["event_integrity"]["null_event_uuid_count"],
            "timestamp_nulls": event_table["event_integrity"]["null_timestamp_count"],
        },
        "acceptance": {
            "required_tables_present": True,
            "event_schema_valid": True,
            "edge_labels_present": edge_labels["row_count"] > 0,
            "node_labels_present": node_labels["row_count"] > 0,
            "preflight_only": True,
            "model_trained": False,
            "detection_effectiveness_established": False,
        },
        "limitations": [
            "This is a metadata/schema preflight, not a detection experiment.",
            "REAPr labels must be identified by name and cited in research outputs.",
            "Do not assume every source event is independently adjudicated or complete.",
            "Do not mix THEIA identifiers with CAM-LDS, LANL or other dataset identities.",
            "Chronological and attack-group splits must be built before model evaluation.",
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
