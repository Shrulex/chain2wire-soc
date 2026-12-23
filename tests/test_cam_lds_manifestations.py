from __future__ import annotations

import csv
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from eval.cam_lds_manifestations import _git_blob_sha1, build_manifestation_manifest


def write_labels(path: Path) -> str:
    labels = {
        "1_variant-1": {
            "scenario_variant": "1_variant",
            "event_id": "1",
            "metadata": {
                "T1059.001": {"tactics": ["execution"], "technique_name": "PowerShell"},
            },
            "cmd": "not emitted",
        },
        "1_variant-2": {
            "scenario_variant": "1_variant",
            "event_id": "2",
            "metadata": {
                "T1059.001": {"tactics": ["execution"], "technique_name": "PowerShell"},
                "T1105": {"tactics": ["command-and-control"], "technique_name": "Ingress Tool Transfer"},
            },
            "cmd": "not emitted",
        },
    }
    raw = json.dumps(labels, sort_keys=True).encode()
    path.write_bytes(raw)
    return _git_blob_sha1(raw)


def write_times(path: Path) -> str:
    rows = [
        ["1_variant", "execution", "T1059.001", "NA", "1", "command-redacted", "1758565786.0", "1758565796.0"],
        ["1_variant", "execution", "T1059.001", "NA", "1", "command-redacted", "1758565800.0", "1758565810.0"],
        ["1_variant", "executioncommand-and-control", "T1059.001_T1105", "NA", "2", "command-redacted", "1758565820.0", "1758565830.0"],
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["scenario", "tactics", "techniques", "technique_names", "event_id", "cmd", "start", "end"])
        writer.writerows(rows)
    return _git_blob_sha1(path.read_bytes())


class CamLdsManifestationManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "manifestations_filtered.zip"
        self.labels = self.root / "labels.json"
        self.times = self.root / "attack_times.csv"
        self.labels_sha = write_labels(self.labels)
        self.times_sha = write_times(self.times)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _archive(self) -> str:
        repeated = b"same auth event\n"
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "manifestations_filtered/steps/1_variant-1/host-a/logs/auth.log",
                repeated,
            )
            archive.writestr(
                "manifestations_filtered/steps/1_variant-1/host-b/logs/eve.json",
                b'{"event_type":"alert"}\n',
            )
            archive.writestr(
                "manifestations_filtered/steps/1_variant-2/host-a/logs/auth.log",
                repeated,
            )
            archive.writestr(
                "manifestations_filtered/techniques/T1059.001/host-a/logs/auth.log",
                b"duplicate derived view ignored\n",
            )
        return hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()

    def test_builds_step_manifest_and_preserves_multi_interval_labels(self) -> None:
        md5 = self._archive()
        report = build_manifestation_manifest(
            self.archive,
            expected_md5=md5,
            labels_json_path=self.labels,
            attack_times_csv_path=self.times,
            expected_labels_blob_sha1=self.labels_sha,
            expected_attack_times_blob_sha1=self.times_sha,
        )
        self.assertEqual(report["labels_source"]["label_step_count"], 2)
        self.assertEqual(report["attack_times_source"]["attack_time_interval_row_count"], 3)
        self.assertEqual(report["attack_times_source"]["step_keys_with_multiple_intervals"], 1)
        self.assertEqual(report["summary"]["manifestation_step_key_count"], 2)
        self.assertEqual(report["summary"]["label_coverage"], 1.0)
        self.assertEqual(report["summary"]["cross_step_duplicate_hash_group_count"], 1)
        self.assertEqual(report["summary"]["cross_variant_duplicate_hash_group_count"], 0)
        steps = {step["step_key"]: step for step in report["steps"]}
        self.assertEqual(len(steps["1_variant-1"]["time_intervals"]), 2)
        self.assertEqual(steps["1_variant-1"]["technique_ids"], ["T1059.001"])
        self.assertEqual(steps["1_variant-2"]["technique_ids"], ["T1059.001", "T1105"])
        self.assertTrue(steps["1_variant-2"]["multi_label"])
        self.assertEqual(steps["1_variant-1"]["file_count"], 2)
        serialized = json.dumps(report)
        self.assertNotIn("not emitted", serialized)
        self.assertNotIn("command-redacted", serialized)
        self.assertNotIn("same auth event", serialized)

    def test_rejects_label_and_interval_technique_mismatch(self) -> None:
        md5 = self._archive()
        raw = self.times.read_text(encoding="utf-8").replace("T1059.001_T1105", "T1059.001")
        self.times.write_text(raw, encoding="utf-8")
        bad_sha = _git_blob_sha1(self.times.read_bytes())
        with self.assertRaisesRegex(ValueError, "technique-set mismatch"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=bad_sha,
            )

    def test_rejects_unlabelled_step_folder(self) -> None:
        self._archive()
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr(
                "manifestations_filtered/steps/1_variant-99/host-a/logs/auth.log",
                b"unknown step\n",
            )
        md5 = hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()
        with self.assertRaisesRegex(ValueError, "no ground-truth label"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=self.times_sha,
            )

    def test_rejects_path_traversal(self) -> None:
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifestations_filtered/steps/1_variant-1/host-a/logs/auth.log", b"safe\\n")
            archive.writestr("../outside.txt", b"unsafe\\n")
        md5 = hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()
        with self.assertRaisesRegex(ValueError, "unsafe ZIP member path|traversal"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=self.times_sha,
            )

    def test_rejects_symbolic_link_member(self) -> None:
        symlink = zipfile.ZipInfo("manifestations_filtered/steps/1_variant-1/host-a/logs/link")
        symlink.create_system = 3
        symlink.external_attr = 0o120777 << 16
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "manifestations_filtered/steps/1_variant-1/host-a/logs/auth.log",
                b"safe\\n",
            )
            archive.writestr(symlink, b"target")
        md5 = hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=self.times_sha,
            )

    def test_rejects_duplicate_normalized_member_path(self) -> None:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(
                    "manifestations_filtered/steps/1_variant-1/host-a/logs/auth.log",
                    b"first\\n",
                )
                archive.writestr(
                    "manifestations_filtered/steps/1_variant-1/host-a/logs/auth.log",
                    b"second\\n",
                )
        md5 = hashlib.md5(self.archive.read_bytes(), usedforsecurity=False).hexdigest()
        with self.assertRaisesRegex(ValueError, "duplicate normalized ZIP member path"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=self.times_sha,
            )

    def test_rejects_wrong_pinned_labels_blob_sha(self) -> None:
        md5 = self._archive()
        with self.assertRaisesRegex(ValueError, "labels.json Git blob SHA-1"):
            build_manifestation_manifest(
                self.archive,
                expected_md5=md5,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1="0" * 40,
                expected_attack_times_blob_sha1=self.times_sha,
            )

    def test_rejects_wrong_archive_md5(self) -> None:
        self._archive()
        with self.assertRaisesRegex(ValueError, "MD5"):
            build_manifestation_manifest(
                self.archive,
                expected_md5="0" * 32,
                labels_json_path=self.labels,
                attack_times_csv_path=self.times,
                expected_labels_blob_sha1=self.labels_sha,
                expected_attack_times_blob_sha1=self.times_sha,
            )


if __name__ == "__main__":
    unittest.main()
