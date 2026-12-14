from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import pytest

from eval.optc_profiler import profile_dataset


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(item, separators=(",", ":")) + "\n" for item in records),
        encoding="utf-8",
    )


def test_optc_profiler_hashes_inputs_and_reports_known_errata(tmp_path):
    ecar = tmp_path / "ecar.jsonl"
    ecar_bro = tmp_path / "bridge_records.jsonl"
    bro = tmp_path / "bro.jsonl"
    _write_jsonl(
        ecar,
        [
            {
                "id": "event-1",
                "hostname": "host-a",
                "object": "PROCESS",
                "objectID": "proc-1",
                "action": "PROCESS_CREATE",
                "pid": -1,
                "timestamp_ms": 1700000000000,
            },
            {
                "id": "event-2",
                "hostname": "host-a",
                "object": "PROCESS",
                "objectID": "proc-1",
                "action": "PROCESS_CREATE",
                "pid": 0,
                "timestamp": 1700000001,
            },
            {
                "id": "event-3",
                "hostname": "host-a",
                "object": "MODULE",
                "objectID": "module-1",
                "action": "MODULE_LOAD",
                "hash": None,
                "path": r"C:\\Windows\\System32\\sample.dll",
            },
            {
                "id": "event-4",
                "hostname": "host-a",
                "object": "FLOW",
                "action": "FLOW-OPEN",
                "properties": {"acuity_level": 0, "path": "/device/HardDisk0/sample"},
            },
        ],
    )
    _write_jsonl(ecar_bro, [{"action": "FLOW-START", "bro-id": "CXYZ123"}])
    _write_jsonl(bro, [{"uid": "CXYZ123"}, {"uid": "COTHER"}])

    report = profile_dataset([ecar], [ecar_bro], [bro], max_records_per_file=100)
    assert report["ground_truth_admitted"] is False
    assert report["attack_or_benign_labels_assigned"] is False
    assert report["groups"]["ecar"]["records_profiled"] == 4
    assert report["groups"]["ecar"]["duplicate_process_object_occurrences_after_first"] == 1
    assert report["groups"]["ecar"]["process_identifier_sentinels"] == {"pid": 2}
    assert report["groups"]["ecar"]["module_loads_missing_hash"] == 1
    assert report["groups"]["ecar"]["flow_open_invalid_or_missing_acuity"] == 1
    assert report["groups"]["ecar"]["path_style_occurrences"] == {
        "windows_drive": 1,
        "device_harddisk": 1,
    }
    assert report["groups"]["ecar_bro"]["distinct_bro_ids"] == 1
    assert report["candidate_bro_id_overlap"]["uid"]["distinct_exact_string_matches"] == 1
    assert report["candidate_bro_id_overlap"]["uid"]["semantic_join_validated"] is False

    manifest = report["groups"]["ecar"]["files"][0]
    assert manifest["sha256_raw_file"] == hashlib.sha256(ecar.read_bytes()).hexdigest()
    assert manifest["bytes"] == ecar.stat().st_size


def test_optc_profiler_supports_gzip_and_marks_record_limit(tmp_path):
    ecar = tmp_path / "ecar.jsonl.gz"
    raw = b'{"id":"one","action":"EXEC"}\n{"id":"two","action":"EXEC"}\n'
    with gzip.open(ecar, "wb") as stream:
        stream.write(raw)

    report = profile_dataset([ecar], [], [], max_records_per_file=1)
    assert report["groups"]["ecar"]["records_profiled"] == 1
    file_info = report["groups"]["ecar"]["files"][0]
    assert file_info["compression"] == "gzip"
    assert file_info["truncated_at_limit"] is True
    assert any("stopped at max_records_per_file=1" in warning for warning in report["warnings"])


def test_optc_profiler_rejects_non_object_jsonl_records(tmp_path):
    ecar = tmp_path / "ecar.jsonl"
    ecar.write_text('["not", "an", "event"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="must be an object"):
        profile_dataset([ecar], [], [])


def test_optc_profiler_rejects_oversized_lines(tmp_path):
    ecar = tmp_path / "ecar.jsonl"
    ecar.write_text('{"payload":"' + ("x" * 1_048_600) + '"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="exceeds 1048576 bytes"):
        profile_dataset([ecar], [], [])


def test_optc_profiler_does_not_scan_beyond_bro_record_limit(tmp_path):
    ecar = tmp_path / "events.jsonl"
    bridge = tmp_path / "bridge.jsonl"
    bro = tmp_path / "network.jsonl"
    _write_jsonl(ecar, [{"id": "e1"}])
    _write_jsonl(bridge, [{"bro-id": "later-flow"}])
    _write_jsonl(bro, [{"uid": "earlier-flow"}, {"uid": "later-flow"}])

    report = profile_dataset(
        [ecar], [bridge], [bro], max_records_per_file=1
    )
    assert report["groups"]["bro"]["records_profiled"] == 1
    assert report["candidate_bro_id_overlap"]["uid"]["distinct_exact_string_matches"] == 0
    assert report["groups"]["bro"]["files"][0]["truncated_at_limit"] is True


def test_optc_profiler_rejects_files_over_the_configured_size_limit(tmp_path):
    ecar = tmp_path / "events.jsonl"
    ecar.write_text('{"id":"one"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="exceeds max_file_bytes=4"):
        profile_dataset([ecar], [], [], max_file_bytes=4)



def test_optc_profiler_enforces_uncompressed_budget_for_gzip_input(tmp_path):
    ecar = tmp_path / "compressed-events.jsonl.gz"
    raw = b'{"id":"one"}\n{"id":"two"}\n'
    with gzip.open(ecar, "wb") as stream:
        stream.write(raw)

    first_record_bytes = len(b'{"id":"one"}\n')
    with pytest.raises(ValueError, match="uncompressed input exceeds max_uncompressed_bytes_per_file"):
        profile_dataset(
            [ecar],
            [],
            [],
            max_uncompressed_bytes_per_file=first_record_bytes,
        )


def test_optc_profiler_reports_uncompressed_bytes_and_accepts_exact_budget(tmp_path):
    ecar = tmp_path / "events.jsonl.gz"
    raw = b'{"id":"one"}\n{"id":"two"}\n'
    with gzip.open(ecar, "wb") as stream:
        stream.write(raw)

    report = profile_dataset(
        [ecar],
        [],
        [],
        max_uncompressed_bytes_per_file=len(raw),
    )
    manifest = report["groups"]["ecar"]["files"][0]
    assert manifest["uncompressed_bytes_read"] == len(raw)
    assert manifest["records_profiled"] == 2
    assert report["limits"]["max_uncompressed_bytes_per_file"] == len(raw)


def test_optc_profiler_rejects_non_positive_uncompressed_budget(tmp_path):
    ecar = tmp_path / "events.jsonl"
    _write_jsonl(ecar, [{"id": "one"}])
    with pytest.raises(ValueError, match="max_uncompressed_bytes_per_file must be at least 1"):
        profile_dataset([ecar], [], [], max_uncompressed_bytes_per_file=0)
