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

def test_reviewers_receive_separate_files_without_each_others_verdicts(tmp_path):
    rows = []
    for index in range(3):
        rows.append({
            "step_event_row_sha256": f"{index:064x}",
            "step_file": "SC4/OUTBOUND_CONN.csv",
            "step_row": index + 2,
            "source_archive_member": "sanidata/sc4/zeek_dns.csv",
            "raw_line_number_1_indexed": index + 1,
            "raw_line_sha256": f"{index + 10:064x}",
            "status": "CANDIDATE_UNIQUE",
        })
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({"archive_sha256": "b" * 64, "schema_version": "1.0.0", "rows": rows}), encoding="utf-8")
    out = tmp_path / "review"
    manifest = build_packet(audit, out, candidate_count=3, unresolved_count=0)
    with (out / "R1_LINEAGE_REVIEWER_1.csv").open(encoding="utf-8", newline="") as handle:
        reviewer_1 = list(csv.DictReader(handle))
    with (out / "R1_LINEAGE_REVIEWER_2.csv").open(encoding="utf-8", newline="") as handle:
        reviewer_2 = list(csv.DictReader(handle))
    assert len(reviewer_1) == len(reviewer_2) == 3
    assert "reviewer_1_verdict" in reviewer_1[0]
    assert "reviewer_2_verdict" not in reviewer_1[0]
    assert "reviewer_2_verdict" in reviewer_2[0]
    assert "reviewer_1_verdict" not in reviewer_2[0]
    assert {row["blind_sample_id"] for row in reviewer_1} == {row["blind_sample_id"] for row in reviewer_2}
    assert manifest["reviewer_files"]["reviewer_1"]["sha256"]
    assert manifest["reviewer_files"]["reviewer_2"]["sha256"]


def test_ambiguous_and_reverse_collision_rows_enter_unresolved_review_sample(tmp_path):
    rows = []
    for index, status in enumerate(["AMBIGUOUS_MULTIPLE_RAW_RECORDS", "REVERSE_COLLISION"]):
        rows.append({
            "step_event_row_sha256": f"{index + 20:064x}",
            "step_file": "SC4/OUTBOUND_CONN.csv",
            "step_row": index + 20,
            "source_archive_member": "sanidata/sc4/eve.json",
            "status": status,
            **({"candidate_count": 2, "candidate_raw_records": [
                {"line": 101, "line_sha256": "a" * 64, "matched_fields": ["timestamp", "src_ip"]},
                {"line": 102, "line_sha256": "b" * 64, "matched_fields": ["timestamp", "src_ip"]},
            ]} if status == "AMBIGUOUS_MULTIPLE_RAW_RECORDS" else {}),
        })
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({"archive_sha256": "c" * 64, "schema_version": "1.0.0", "rows": rows}), encoding="utf-8")
    manifest = build_packet(audit, tmp_path / "review", candidate_count=0, ambiguous_count=10, unresolved_count=10)
    assert manifest["actual_candidate_sample"] == 0
    assert manifest["actual_ambiguous_sample"] == 1
    assert manifest["actual_unresolved_sample"] == 1
    with (tmp_path / "review" / "R1_LINEAGE_BLINDED_REVIEW.csv").open(encoding="utf-8", newline="") as handle:
        packet = list(csv.DictReader(handle))
    assert {row["review_task"] for row in packet} == {
        "REVIEW_AMBIGUOUS_CANDIDATES", "LOCATE_OR_EXPLAIN_UNRESOLVED"
    }
    ambiguous = next(row for row in packet if row["review_task"] == "REVIEW_AMBIGUOUS_CANDIDATES")
    assert ambiguous["candidate_count"] == "2"
    assert len(json.loads(ambiguous["candidate_raw_record_locators_json"])) == 2
