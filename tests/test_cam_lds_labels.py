from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eval.cam_lds_labels import normalize_attackmate_archive


class CamLdsAttackMateNormalizerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "scenario_2_rootkit.zip"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self, records: list[dict]) -> str:
        payload = "\n".join(json.dumps(record) for record in records) + "\n"
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("scenario_2_rootkit/attacker/logs/attackmate.json", payload)
        return hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()

    def test_normalizes_command_start_context_without_exposing_raw_command(self) -> None:
        md5 = self._write([{
            "start-datetime": "2026-01-01T10:00:00+05:30",
            "type": "shell",
            "cmd": "sudo cat /etc/shadow",
            "parameters": {"background": False, "save": "/tmp/private.out"},
        }])
        report = normalize_attackmate_archive(self.archive, expected_md5=md5)
        self.assertEqual(report["normalized_event_count"], 1)
        event = report["events"][0]
        self.assertEqual(event["timestamp_status"], "timezone_aware")
        self.assertEqual(event["timestamp_utc"], "2026-01-01T04:30:00Z")
        self.assertEqual(event["action_type"], "shell")
        self.assertEqual(event["parameter_keys"], ["background", "save"])
        self.assertIsNone(event["mitre_technique_id"])
        self.assertIsNone(event["host_identity"])
        self.assertFalse(event["execution_outcome_included"])
        serialized = json.dumps(report)
        self.assertNotIn("sudo cat /etc/shadow", serialized)
        self.assertNotIn("/tmp/private.out", serialized)

    def test_naive_timestamp_is_not_silently_converted_to_utc(self) -> None:
        md5 = self._write([{
            "start-datetime": "2026-01-01T10:00:00",
            "type": "shell",
            "cmd": "id",
            "parameters": {},
        }])
        event = normalize_attackmate_archive(self.archive, expected_md5=md5)["events"][0]
        self.assertEqual(event["timestamp_status"], "timezone_unspecified")
        self.assertIsNone(event["timestamp_utc"])
        self.assertEqual(event["timestamp_iso"], "2026-01-01T10:00:00")

    def test_invalid_timestamp_is_preserved_as_unparseable(self) -> None:
        md5 = self._write([{
            "start-datetime": "not-a-time",
            "type": "shell",
            "cmd": "id",
            "parameters": {},
        }])
        event = normalize_attackmate_archive(self.archive, expected_md5=md5)["events"][0]
        self.assertEqual(event["timestamp_status"], "unparseable")
        self.assertEqual(event["timestamp_raw"], "not-a-time")

    def test_event_ids_are_deterministic_and_bound_to_source_archive(self) -> None:
        md5 = self._write([{
            "start-datetime": "2026-01-01T10:00:00",
            "type": "shell",
            "cmd": "id",
            "parameters": {},
        }])
        first = normalize_attackmate_archive(self.archive, expected_md5=md5)
        second = normalize_attackmate_archive(self.archive, expected_md5=md5)
        self.assertEqual(first["events"][0]["event_id"], second["events"][0]["event_id"])
        self.assertEqual(first["events"][0]["record_sha256"], second["events"][0]["record_sha256"])

    def test_rejects_wrong_pinned_archive_checksum(self) -> None:
        self._write([{
            "start-datetime": "2026-01-01T10:00:00",
            "type": "shell",
            "cmd": "id",
            "parameters": {},
        }])
        with self.assertRaisesRegex(ValueError, "MD5"):
            normalize_attackmate_archive(self.archive, expected_md5="0" * 32)

    def test_reports_missing_required_fields_without_fabricating_labels(self) -> None:
        md5 = self._write([{"type": "shell", "cmd": "id", "parameters": {}}])
        report = normalize_attackmate_archive(self.archive, expected_md5=md5)
        self.assertEqual(report["normalized_event_count"], 0)
        self.assertEqual(report["invalid_record_count"], 1)
        self.assertIn("start-datetime", report["invalid_records"][0]["missing_fields"])


if __name__ == "__main__":
    unittest.main()
