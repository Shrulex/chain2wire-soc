from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

from eval.cam_lds import inventory_archive


class CamLdsArchivePreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _archive(self, members: list[tuple[str, bytes | zipfile.ZipInfo]]) -> tuple[Path, str]:
        path = self.root / "scenario_2_rootkit.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, value in members:
                if isinstance(value, zipfile.ZipInfo):
                    archive.writestr(value, b"symlink-target")
                else:
                    archive.writestr(name, value)
        digest = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
        return path, digest

    def test_accepts_pinned_scenario_archive_and_reports_hashes(self) -> None:
        attackmate = json.dumps({"steps": [{"technique": "T1059.004"}]}).encode()
        path, md5 = self._archive([
            ("scenario_2_rootkit/attacker/logs/attackmate.json", attackmate),
            ("scenario_2_rootkit/host-a/logs/auth.log", b"sample log"),
            ("scenario_2_rootkit/host-a/logs/eve.json", b'{"event_type":"alert"}\n'),
        ])
        report = inventory_archive(path, expected_md5=md5)
        self.assertTrue(report["archive_md5_verified"])
        self.assertEqual(report["archive_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(report["member_count"], 3)
        self.assertEqual(report["candidate_log_file_count"], 3)
        self.assertEqual(report["attackmate_ground_truth"]["top_level_keys"], ["steps"])
        self.assertIn("controlled testbed", report["limitations"][0].lower())

    def test_accepts_attackmate_jsonl_execution_log(self) -> None:
        rows = [
            {"asctime": "2026-01-01 10:00:00", "levelname": "INFO", "message": "step started"},
            {"asctime": "2026-01-01 10:00:01", "levelname": "INFO", "message": "step finished"},
        ]
        payload = (chr(10).join(json.dumps(row) for row in rows) + chr(10)).encode()
        path, md5 = self._archive([
            ("attacker/logs/attackmate.json", payload),
            ("host-a/logs/auth.log", b"sample log"),
        ])
        report = inventory_archive(path, expected_md5=md5)
        summary = report["attackmate_ground_truth"]
        self.assertEqual(summary["encoding"], "jsonl")
        self.assertEqual(summary["record_count"], 2)
        self.assertEqual(summary["first_record_keys"], ["asctime", "levelname", "message"])
        self.assertEqual(summary["first_record_value_types"]["asctime"], "str")

    def test_rejects_wrong_pinned_md5(self) -> None:
        path, _ = self._archive([("attacker/logs/attackmate.json", b"{}")])
        with self.assertRaisesRegex(ValueError, "MD5"):
            inventory_archive(path, expected_md5="0" * 32)

    def test_rejects_missing_attackmate_ground_truth(self) -> None:
        path, md5 = self._archive([("host-a/logs/auth.log", b"sample")])
        with self.assertRaisesRegex(ValueError, "attackmate"):
            inventory_archive(path, expected_md5=md5)

    def test_rejects_path_traversal(self) -> None:
        path, md5 = self._archive([
            ("attacker/logs/attackmate.json", b"{}"),
            ("../escape.txt", b"no"),
        ])
        with self.assertRaisesRegex(ValueError, "unsafe|traversal"):
            inventory_archive(path, expected_md5=md5)

    def test_rejects_noncanonical_path(self) -> None:
        path, md5 = self._archive([
            ("attacker/logs/attackmate.json", b"{}"),
            ("host-a//logs/auth.log", b"no"),
        ])
        with self.assertRaisesRegex(ValueError, "non-canonical"):
            inventory_archive(path, expected_md5=md5)

    def test_rejects_symbolic_link_member(self) -> None:
        symlink = zipfile.ZipInfo("host-a/logs/link")
        symlink.create_system = 3
        symlink.external_attr = (0o120777 << 16)
        path, md5 = self._archive([
            ("attacker/logs/attackmate.json", b"{}"),
            (symlink.filename, symlink),
        ])
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            inventory_archive(path, expected_md5=md5)

    def test_rejects_duplicate_normalized_member_names(self) -> None:
        path = self.root / "scenario_2_rootkit.zip"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("attacker/logs/attackmate.json", b"{}")
                archive.writestr("host-a/logs/auth.log", b"first")
                archive.writestr("host-a/logs/auth.log", b"second")
        md5 = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inventory_archive(path, expected_md5=md5)


if __name__ == "__main__":
    unittest.main()
