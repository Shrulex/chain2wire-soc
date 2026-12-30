import csv
import json
from pathlib import Path

from eval.build_synthchain_lineage_review_packet import build_packet


def test_blinded_review_packet_is_deterministic_and_hash_only(tmp_path):
    rows = []
    for index in range(8):
        rows.append({
            "step_event_row_sha256": f"{index:064x}",
            "step_file": "SC4/OUTBOUND_CONN.csv",
            "step_row": index + 2,
            "source_archive_member": "sanidata/sc4/eve.json",
            "raw_line_number_1_indexed": index + 1,
            "raw_line_sha256": f"{index + 10:064x}",
            "matched_fields": ["src_ip", "dst_ip", "src_port", "dst_port"],
            "status": "CANDIDATE_UNIQUE",
        })
    for index in range(8, 18):
        rows.append({
            "step_event_row_sha256": f"{index:064x}",
            "step_file": "SC2/AUTH.csv",
            "step_row": index + 2,
            "source_archive_member": "sanidata/sc2/azure_events.csv",
            "status": "UNRESOLVED_RAW_SCHEMA",
        })
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({
        "archive_sha256": "a" * 64, "schema_version": "1.0.0", "rows": rows
    }), encoding="utf-8")
    first = build_packet(audit, tmp_path / "out1", candidate_count=5, unresolved_count=4)
    second = build_packet(audit, tmp_path / "out2", candidate_count=5, unresolved_count=4)
    assert first["review_packet_sha256"] == second["review_packet_sha256"]
    assert first["actual_candidate_sample"] == 5
    assert first["actual_unresolved_sample"] == 4
    packet = tmp_path / "out1" / "R1_LINEAGE_BLINDED_REVIEW.csv"
    with packet.open(encoding="utf-8", newline="") as handle:
        rows_out = list(csv.DictReader(handle))
    assert len(rows_out) == 9
    assert all(not row["reviewer_1_verdict"] and not row["reviewer_2_verdict"] for row in rows_out)
    assert "raw event content" not in packet.read_text(encoding="utf-8")


def test_ambiguous_and_reverse_collision_rows_enter_unresolved_review_sample(tmp_path):
    rows = []
    for index, status in enumerate(["AMBIGUOUS_MULTIPLE_RAW_RECORDS", "REVERSE_COLLISION"]):
        rows.append({
            "step_event_row_sha256": f"{index + 20:064x}",
            "step_file": "SC4/OUTBOUND_CONN.csv",
            "step_row": index + 20,
            "source_archive_member": "sanidata/sc4/eve.json",
            "status": status,
        })
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({"archive_sha256": "c" * 64, "schema_version": "1.0.0", "rows": rows}), encoding="utf-8")
    manifest = build_packet(audit, tmp_path / "review", candidate_count=0, unresolved_count=10)
    assert manifest["actual_candidate_sample"] == 0
    assert manifest["actual_unresolved_sample"] == 2
    assert manifest["sampled_status_counts"]["unresolved"] == {
        "AMBIGUOUS_MULTIPLE_RAW_RECORDS": 1,
        "REVERSE_COLLISION": 1,
    }


def test_reviewer_packets_are_separated_and_include_verified_line_fields(tmp_path):
    rows = [{
        "step_event_row_sha256": "a" * 64,
        "step_file": "SC4/OUTBOUND_CONN.csv",
        "step_row": 10,
        "source_archive_member": "sanidata/sc4/eve.json",
        "raw_line_number_1_indexed": 100,
        "raw_line_sha256": "b" * 64,
        "timestamp_match_mode": "EXACT_TIMESTAMP",
        "status": "CANDIDATE_UNIQUE",
    }]
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({"archive_sha256": "c" * 64, "schema_version": "1.0.0", "rows": rows}), encoding="utf-8")
    output = tmp_path / "review"
    manifest = build_packet(audit, output, candidate_count=1, unresolved_count=0)
    assert manifest["schema_version"] == "1.1.0"
    assert manifest["candidate_match_mode_counts"] == {"EXACT_TIMESTAMP": 1}
    assert manifest["sampled_status_counts"]["candidate"] == {"CANDIDATE_UNIQUE": 1}
    for reviewer_number in (1, 2):
        path = output / f"R1_LINEAGE_REVIEWER_{reviewer_number}.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            rows_out = list(reader)
            fields = reader.fieldnames
        assert len(rows_out) == 1
        assert f"reviewer_{reviewer_number}_verdict" in fields
        assert f"reviewer_{3 - reviewer_number}_verdict" not in fields
        assert "verified_source_archive_member" in fields
        assert "verified_raw_line_number_1_indexed" in fields
        assert "verified_raw_line_sha256" in fields
        assert rows_out[0]["verified_source_archive_member"] == ""
