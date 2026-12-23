from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eval.cam_lds_associate import associate_archive


class CamLdsTemporalAssociationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "scenario_2_rootkit.zip"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self, members: list[tuple[str, bytes]]) -> str:
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, payload in members:
                archive.writestr(name, payload)
        return hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()

    def test_builds_noncausal_candidates_with_timezone_separation(self) -> None:
        attackmate = [
            {
                "start-datetime": "2025-01-01T10:00:00",
                "type": "shell",
                "cmd": "sudo cat /etc/shadow",
                "parameters": {"username": "secret-user"},
            },
            {
                "start-datetime": "2025-01-01T10:00:10Z",
                "type": "ssh",
                "cmd": "connect",
                "parameters": {"hostname": "secret-host"},
            },
            {
                "start-datetime": "not-a-time",
                "type": "sleep",
                "cmd": "sleep",
                "parameters": {},
            },
        ]
        members = [
            (
                "scenario_2_rootkit/attacker/logs/attackmate.json",
                ("\n".join(json.dumps(item) for item in attackmate) + "\n").encode(),
            ),
            (
                "scenario_2_rootkit/host-a/logs/log/auth.log",
                (
                    "2025-01-01T10:00:02 host sshd: Failed password for secret-user\n"
                    "2025-01-01T10:00:03 host sudo: command executed\n"
                ).encode(),
            ),
            (
                "scenario_2_rootkit/host-a/logs/log/audit/audit.log",
                b"type=SYSCALL msg=audit(1735725610.000:123): arch=c000003e syscall=59\n",
            ),
            (
                "scenario_2_rootkit/host-a/logs/log/suricata/eve.json",
                b'{"timestamp":"2025-01-01T10:00:11Z","event_type":"alert","src_ip":"192.0.2.1"}\n',
            ),
            (
                "scenario_2_rootkit/attacker/logs/log/auth.log",
                b"2025-01-01T10:00:01 attacker sshd: Failed password for nobody\n",
            ),
        ]
        md5 = self._write(members)
        report = associate_archive(self.archive, expected_md5=md5, window_seconds=5)
        self.assertEqual(report["attackmate_command_start_record_count"], 3)
        self.assertEqual(report["host_event_count"], 5)
        self.assertEqual(report["attackmate_records_with_ambiguous_candidates"], 1)
        self.assertEqual(report["attackmate_records_with_one_candidate"], 1)
        self.assertEqual(report["attackmate_records_unmatched"], 1)
        self.assertEqual(report["temporal_candidate_link_count"], 3)

        by_index = {item["record_index"]: item for item in report["associations"]}
        self.assertEqual(by_index[1]["timestamp_basis"], "same_attacker_host_timezone_unspecified_wall_clock")
        self.assertEqual(by_index[1]["candidate_status"], "one_temporal_candidate")
        self.assertEqual(by_index[1]["candidate_count"], 1)
        self.assertEqual(by_index[1]["candidates"][0]["host_path_group"], "attacker")
        self.assertEqual(by_index[1]["candidates"][0]["host_path_role"], "attacker_host")
        self.assertEqual(by_index[2]["timestamp_basis"], "timezone_aware_utc")
        self.assertEqual(by_index[2]["candidate_status"], "ambiguous_multiple_temporal_candidates")
        self.assertEqual(by_index[2]["candidate_count"], 2)
        self.assertEqual(by_index[3]["candidate_status"], "unmatched_unparseable_attackmate_timestamp")

        for association in report["associations"]:
            for candidate in association["candidates"]:
                self.assertFalse(candidate["causal"])
                self.assertFalse(candidate["ground_truth_match"])
                self.assertFalse(candidate["selected_as_match"])
                self.assertIsNone(candidate["host_event_label"])
        serialized = json.dumps(report)
        self.assertNotIn("sudo cat /etc/shadow", serialized)
        self.assertNotIn("secret-user", serialized)
        self.assertNotIn("192.0.2.1", serialized)
        self.assertIn("attacker/logs/log/auth.log", serialized)
        self.assertNotIn("host-a/logs/log/auth.log", json.dumps(by_index[1]["candidates"]))

    def test_rejects_wrong_pinned_archive_checksum(self) -> None:
        md5 = self._write([
            ("scenario_2_rootkit/attacker/logs/attackmate.json",
             b'{"start-datetime":"2025-01-01T10:00:00","type":"shell","cmd":"id","parameters":{}}\n'),
        ])
        with self.assertRaisesRegex(ValueError, "MD5"):
            associate_archive(self.archive, expected_md5="0" * 32)

    def test_rejects_invalid_time_window(self) -> None:
        md5 = self._write([
            ("scenario_2_rootkit/attacker/logs/attackmate.json",
             b'{"start-datetime":"2025-01-01T10:00:00","type":"shell","cmd":"id","parameters":{}}\n'),
        ])
        with self.assertRaisesRegex(ValueError, "window_seconds"):
            associate_archive(self.archive, expected_md5=md5, window_seconds=301)


if __name__ == "__main__":
    unittest.main()
