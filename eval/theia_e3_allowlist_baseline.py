"""Canonical T3 THEIA E3 executable/path allowlist diagnostic.

Implements the deterministic baseline described by the official Theseus
evaluation repository. Unlabelled process nodes are treated as benign only
under the audited REAPr T3 protocol; contaminated nodes are excluded.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


DATASET_REVISION = "690e8889c36429db1f62da22ec7ac06254d76e6a"
TIMEZONE = "US/Eastern"
YEAR_MONTH = "2018-04"
SPLIT_DAYS = {"validation": (10,), "train": (11,), "test": (12, 13)}


def _duckdb():
    try:
        import duckdb
    except ImportError as exc:
        raise RuntimeError("THEIA allowlist baseline requires DuckDB; install the research extra") from exc
    return duckdb


def _day_bounds_ns(day: int) -> tuple[int, int]:
    zone = ZoneInfo(TIMEZONE)
    start = datetime.strptime(f"{YEAR_MONTH}-{day:02d}", "%Y-%m-%d").replace(tzinfo=zone)
    end = datetime.strptime(f"{YEAR_MONTH}-{day + 1:02d}", "%Y-%m-%d").replace(tzinfo=zone)
    return int(start.timestamp() * 1_000_000_000), int(end.timestamp() * 1_000_000_000)


def _active_process_ids(
    connection: Any, event_path: str, split_days: dict[str, tuple[int, ...]]
) -> dict[str, set[str]]:
    bounds = {name: [_day_bounds_ns(day) for day in days] for name, days in split_days.items()}
    clauses: list[str] = []
    params: list[Any] = [event_path]
    for split, day_bounds in bounds.items():
        for start, end in day_bounds:
            clauses.append("(timestamp_rec >= ? AND timestamp_rec < ?)")
            params.extend([start, end])
    filter_sql = " OR ".join(clauses)
    query = f"""
        WITH t3 AS MATERIALIZED (
            SELECT src_index_id, dst_index_id, timestamp_rec
            FROM read_parquet(?)
            WHERE {filter_sql}
        ),
        active AS (
            SELECT
                CASE
                    {" ".join(f"WHEN timestamp_rec >= {start} AND timestamp_rec < {end} THEN '{split}'" for split, ranges in bounds.items() for start, end in ranges)}
                    ELSE 'outside'
                END AS split,
                src_index_id AS index_id
            FROM t3
            WHERE src_index_id IS NOT NULL
            UNION ALL
            SELECT
                CASE
                    {" ".join(f"WHEN timestamp_rec >= {start} AND timestamp_rec < {end} THEN '{split}'" for split, ranges in bounds.items() for start, end in ranges)}
                    ELSE 'outside'
                END AS split,
                dst_index_id AS index_id
            FROM t3
            WHERE dst_index_id IS NOT NULL
        )
        SELECT split, CAST(index_id AS VARCHAR)
        FROM active
        WHERE split IN ('train', 'validation', 'test')
        GROUP BY split, index_id
    """
    # The CASE expressions contain only the fixed, source-controlled date bounds.
    rows = connection.execute(query, params).fetchall()
    result = {name: set() for name in SPLIT_DAYS}
    for split, index_id in rows:
        result[str(split)].add(str(index_id))
    return result


def _metrics(flagged: set[str], attacks: set[str], universe: set[str]) -> dict[str, Any]:
    tp = len(flagged & attacks)
    fp = len(flagged - attacks)
    fn = len(attacks - flagged)
    tn = len(universe - flagged - attacks)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    denominator = ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** 0.5
    mcc = ((tp * tn - fp * fn) / denominator) if denominator else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall, "f1": f1,
        "false_positive_rate": fpr, "mcc": mcc,
    }


def _command_feature(command: str, mode: str) -> str:
    value = command.strip()
    if mode == "full":
        return value
    if mode == "executable":
        return value.split(" ", 1)[0]
    raise ValueError("cmd_mode must be executable or full")


def run_theia_allowlist_baseline(
    dataset_dir: str | Path, protocol: str = "canonical"
) -> dict[str, Any]:
    if protocol == "canonical":
        split_days = SPLIT_DAYS
    elif protocol == "strict_chronological":
        # Train on 10 April, validate on 11 April, and retain 12–13 April as test.
        split_days = {"train": (10,), "validation": (11,), "test": (12, 13)}
    else:
        raise ValueError("protocol must be canonical or strict_chronological")
    root = Path(dataset_dir)
    required = (
        "event_table.parquet",
        "process_node_table.parquet",
        "reapr_node_labels.parquet",
    )
    missing = [name for name in required if not (root / name).is_file()]
    if missing:
        raise ValueError(f"THEIA allowlist baseline is missing required tables: {missing}")

    duckdb = _duckdb()
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute("SET memory_limit='4GB'")
        connection.execute("SET threads=2")
        event_path = str((root / "event_table.parquet").resolve())
        process_path = str((root / "process_node_table.parquet").resolve())
        labels_path = str((root / "reapr_node_labels.parquet").resolve())

        active = _active_process_ids(connection, event_path, split_days)
        process_rows = connection.execute(
            """
            SELECT node_uuid, CAST(index_id AS VARCHAR), COALESCE(path, ''), COALESCE(cmd, '')
            FROM read_parquet(?)
            """,
            [process_path],
        ).fetchall()
        process_by_id: dict[str, tuple[str, str, str]] = {}
        uuid_to_id: dict[str, str] = {}
        for node_uuid, index_id, path, command in process_rows:
            key = str(index_id)
            uuid = str(node_uuid)
            if key in process_by_id or uuid in uuid_to_id:
                raise ValueError("process node index_id or node_uuid is not unique")
            process_by_id[key] = (str(path or ""), str(command or ""), uuid)
            uuid_to_id[uuid] = key

        label_rows = connection.execute(
            "SELECT attack_chain, uuid, label FROM read_parquet(?)",
            [labels_path],
        ).fetchall()
        attacks: set[str] = set()
        contaminated: set[str] = set()
        unmatched_labels: list[str] = []
        unknown_label_values: list[str] = []
        for _chain, uuid_value, label_value in label_rows:
            uuid = str(uuid_value)
            node_id = uuid_to_id.get(uuid)
            if node_id is None:
                unmatched_labels.append(uuid)
                continue
            label = str(label_value).strip().lower()
            if label == "attack":
                attacks.add(node_id)
            elif label == "contaminated":
                contaminated.add(node_id)
            else:
                unknown_label_values.append(label)
        if unmatched_labels:
            raise ValueError(f"{len(unmatched_labels)} REAPr process labels do not resolve to process nodes")
        if unknown_label_values:
            raise ValueError(f"unexpected REAPr process label values: {sorted(set(unknown_label_values))}")
        if attacks.intersection(contaminated):
            raise ValueError("REAPr attack and contaminated process labels overlap")

        active_processes = {
            split: active[split].intersection(process_by_id)
            for split in SPLIT_DAYS
        }
        train_nodes = active_processes["train"]
        validation_nodes = active_processes["validation"]
        test_nodes = active_processes["test"]
        if not train_nodes or not validation_nodes or not test_nodes:
            raise ValueError("canonical T3 train/validation/test split produced an empty process set")

        # The chronological sensitivity baseline learns only from earlier, unlabelled
        # process nodes. Attack/contaminated labels are never allowed into its vocabulary.
        train_vocabulary_nodes = (
            train_nodes - attacks - contaminated
            if protocol == "strict_chronological"
            else train_nodes
        )
        train_paths = {
            process_by_id[node_id][0]
            for node_id in train_vocabulary_nodes if process_by_id[node_id][0]
        }
        train_commands = {
            mode: {
                _command_feature(process_by_id[node_id][1], mode)
                for node_id in train_vocabulary_nodes if process_by_id[node_id][1]
            }
            for mode in ("executable", "full")
        }

        test_contaminated = test_nodes.intersection(contaminated)
        test_universe = test_nodes - test_contaminated
        test_attacks = test_universe.intersection(attacks)
        if not test_attacks:
            raise ValueError("canonical T3 test split contains no REAPr attack-labelled process nodes")

        results: dict[str, Any] = {}
        for mode in ("executable", "full"):
            flagged: set[str] = set()
            test_commands: set[str] = set()
            test_paths: set[str] = set()
            for node_id in test_universe:
                path, command, _uuid = process_by_id[node_id]
                command_feature = _command_feature(command, mode) if command else ""
                if command_feature:
                    test_commands.add(command_feature)
                if path:
                    test_paths.add(path)
                novel_command = bool(command_feature) and command_feature not in train_commands[mode]
                novel_path = bool(path) and path not in train_paths
                if novel_command or novel_path:
                    flagged.add(node_id)
            results[mode] = {
                "metrics": _metrics(flagged, test_attacks, test_universe),
                "train_command_vocabulary_size": len(train_commands[mode]),
                "train_path_vocabulary_size": len(train_paths),
                "novel_test_commands": len(test_commands - train_commands[mode]),
                "novel_test_paths": len(test_paths - train_paths),
                "flagged_test_process_count": len(flagged),
            }

        validation_summary = {
            "active_process_count": len(validation_nodes),
            "attack_label_count": len(validation_nodes.intersection(attacks)),
            "contaminated_label_count": len(validation_nodes.intersection(contaminated)),
            "used_for_training": False,
            "used_for_threshold_tuning": False,
        }
        return {
            "experiment": "theia-e3-reapr-t3-allowlist-diagnostic-0.2.0",
            "evaluation_protocol": protocol,
            "dataset": {
                "id": "alafage/darpa_tc_e3_theia",
                "revision": DATASET_REVISION,
                "label_source": "REAPr reapr_node_labels.parquet",
                "protocol_reference": "Guerra et al., NDSS 2027, official Theseus repository",
            },
            "split": {
                "timezone": TIMEZONE,
                "t3_days": [f"2018-04-{day:02d}" for day in sorted({day for days in split_days.values() for day in days})],
                "train_days": [f"2018-04-{day:02d}" for day in split_days["train"]],
                "validation_days": [f"2018-04-{day:02d}" for day in split_days["validation"]],
                "test_days": [f"2018-04-{day:02d}" for day in split_days["test"]],
                "train_active_process_count": len(train_nodes),
                "train_vocabulary_process_count": len(train_vocabulary_nodes),
                "labelled_train_nodes_excluded_from_vocabulary": len(train_nodes.intersection(attacks | contaminated)) if protocol == "strict_chronological" else 0,
                "test_active_process_count": len(test_nodes),
                "test_contaminated_excluded": len(test_contaminated),
                "test_scoring_universe": len(test_universe),
                "test_attack_process_count": len(test_attacks),
                "test_unlabelled_process_count_treated_as_benign": len(test_universe - test_attacks),
                "unmatched_label_count": len(unmatched_labels),
                "grouping": "T3 temporal split; no T1/T2 rows used",
                "strict_train_before_validation": max(split_days["train"]) < min(split_days["validation"]),
            },
            "validation": validation_summary,
            "results": results,
            "label_semantics": {
                "positive": "REAPr process nodes labelled attack",
                "excluded": "REAPr process nodes labelled contaminated",
                "negative": "unlabelled process nodes in audited T3 scoring universe only",
                "unlabelled_events_or_file_netflow_nodes_are_not_benign": True,
            },
            "interpretation_boundary": (
                "This reproduces a deterministic executable/path novelty allowlist diagnostic "
                "on the canonical THEIA E3 T3 process split. Unlabelled process nodes are "
                "treated as benign only under the cited audited REAPr T3 protocol after "
                "contaminated-node exclusion. It is a baseline, not a trained graph detector, "
                "and does not establish the Chain2Wire provenance-correlation hypothesis."
            ),
        }
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--protocol", choices=("canonical", "strict_chronological"), default="canonical")
    args = parser.parse_args()
    report = run_theia_allowlist_baseline(args.dataset_dir, protocol=args.protocol)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "theia_e3_allowlist_baseline_complete",
        "test_process_count": report["split"]["test_active_process_count"],
        "attack_process_count": report["split"]["test_attack_process_count"],
        "results": {mode: item["metrics"] for mode, item in report["results"].items()},
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
