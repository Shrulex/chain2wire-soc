from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eval.cam_lds_profile import MAX_TOTAL_BYTES, profile_archive


class CamLdsProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "profile.zip"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self, members: list[tuple[str, bytes]]) -> None:
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, payload in members:
                archive.writestr(name, payload)

    def test_profiles_jsonl_csv_xml_and_text_without_raw_values(self) -> None:
        self._write([
            ("scenario_2_rootkit/attacker/logs/attackmate.json",
             b'{"type":"shell","cmd":"whoami","parameters":{},"start-datetime":"2026-01-01T10:00:00"}\n'),
            ("scenario_2_rootkit/host-a/logs/eve.json",
             b'{"event_type":"alert","src_ip":"192.0.2.1","alert":{"signature":"secret-payload"}}\n'),
            ("scenario_2_rootkit/host-a/logs/records.csv",
             b'timestamp,user,event\n2026-01-01T10:00:00Z,alice,login\n'),
            ("scenario_2_rootkit/host-a/logs/events.xml",
             b'<events><event><type>login</type></event></events>'),
            ("scenario_2_rootkit/host-a/logs/auth.log",
             b'Jan  1 10:00:00 host sshd[10]: Failed password for alice\n'),
        ])
        report = profile_archive(self.archive)
        self.assertEqual(report["candidate_text_member_count"], 5)
        self.assertEqual(report["profiled_member_count"], 5)
        by_name = {item["member"].split("/")[-1]: item for item in report["members"]}
        self.assertEqual(by_name["eve.json"]["structure"]["encoding"], "json")
        self.assertIn("src_ip", by_name["eve.json"]["structure"]["field_frequency"])
        self.assertEqual(by_name["records.csv"]["header_fields"], ["timestamp", "user", "event"])
        self.assertEqual(by_name["events.xml"]["xml_root"], "events")
        self.assertGreater(by_name["auth.log"]["content_signatures"]["ssh_auth"], 0)
        serialized = json.dumps(report)
        self.assertNotIn("secret-payload", serialized)
        self.assertNotIn("192.0.2.1", serialized)
        self.assertNotIn("Failed password for alice", serialized)

    def test_profile_byte_budget_is_enforced(self) -> None:
        self._write([
            ("host-a/logs/one.log", b"A" * (MAX_TOTAL_BYTES + 1)),
            ("host-a/logs/two.log", b"B" * 1024),
        ])
        report = profile_archive(self.archive)
        self.assertLessEqual(report["profiled_bytes"], MAX_TOTAL_BYTES)

    def test_rejects_non_zip_input(self) -> None:
        self.archive.write_text("not a zip", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ZIP"):
            profile_archive(self.archive)


if __name__ == "__main__":
    unittest.main()
