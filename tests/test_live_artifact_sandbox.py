from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from services.live.artifact_sandbox import LiveArtifactScanError, LiveArtifactScanner


IMAGE = "ghcr.io/example/chain2wire-static-scan@sha256:" + "a" * 64
SCANNER = Path(__file__).resolve().parents[1] / "lab" / "artifact-sandbox" / "scan_artifact.py"
HAS_YARA = importlib.util.find_spec("yara") is not None


class FakeRuntime:
    def __init__(self, *, report=None, returncode=0):
        self.report = report
        self.returncode = returncode
        self.calls = []

    def run_with_input(self, arguments, payload, *, timeout_seconds):
        self.calls.append((arguments, payload, timeout_seconds))
        report = self.report or {
            "scanner_version": "yara-static-inspector-0.2.0",
            "status": "no_signature_match",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "input_bytes": len(payload),
            "findings": [],
            "blocked": False,
            "execution_performed": False,
            "extraction_performed": False,
            "yara_engine_available": True,
            "yara_engine_version": "4.5.4",
            "yara_ruleset_sha256": "a" * 64,
            "yara_scan_complete": True,
            "yara_scanned_files": 1,
            "yara_scanned_bytes": len(payload),
            "yara_matches": [],
        }
        return type("Result", (), {
            "returncode": self.returncode,
            "stdout": json.dumps(report),
            "stderr": "",
        })()


def run_static(payload: bytes) -> dict:
    result = subprocess.run(
        [sys.executable, str(SCANNER)],
        input=payload,
        capture_output=True,
        check=True,
        timeout=10,
    )
    return json.loads(result.stdout)


def test_scanner_requires_digest_pinned_image_and_bounded_limits():
    with pytest.raises(ValueError, match="immutable sha256 image ID or registry digest"):
        LiveArtifactScanner(image="latest")
    with pytest.raises(ValueError, match="between 1 KiB and 16 MiB"):
        LiveArtifactScanner(image=IMAGE, max_input_bytes=1024 * 1024 * 32)
    with pytest.raises(ValueError, match="timeout_seconds"):
        LiveArtifactScanner(image=IMAGE, timeout_seconds=60)


def test_scanner_passes_only_stdin_bytes_and_uses_closed_container_profile():
    runtime = FakeRuntime()
    scanner = LiveArtifactScanner(image=IMAGE, runtime=runtime)
    payload = b"small authorised static input"
    report = scanner.scan(payload)
    assert report["sha256"] == hashlib.sha256(payload).hexdigest()
    arguments, received_payload, timeout = runtime.calls[0]
    assert received_payload == payload
    assert arguments[0:4] == ["run", "--rm", "--interactive", "--network"]
    assert arguments[arguments.index("--network") + 1] == "none"
    assert "--read-only" in arguments
    assert arguments[arguments.index("--cap-drop") + 1] == "ALL"
    assert "--cap-add" not in arguments
    assert "--mount" not in arguments
    assert "-v" not in arguments
    assert "--privileged" not in arguments
    assert "--publish" not in arguments
    assert not any("docker.sock" in value for value in arguments)
    assert not any(value == "python" for value in arguments)
    assert timeout == 8.0


def test_scanner_rejects_oversized_empty_and_invalid_container_output():
    runtime = FakeRuntime()
    scanner = LiveArtifactScanner(image=IMAGE, runtime=runtime, max_input_bytes=1024)
    with pytest.raises(ValueError, match="non-empty"):
        scanner.scan(b"")
    with pytest.raises(ValueError, match="size bound"):
        scanner.scan(b"x" * 1025)
    tampered = FakeRuntime(report={
        "scanner_version": "yara-static-inspector-0.2.0",
        "sha256": "0" * 64, "input_bytes": 2,
        "execution_performed": False, "extraction_performed": False,
        "findings": [], "yara_engine_available": True,
        "yara_engine_version": "4.5.4", "yara_ruleset_sha256": "a" * 64,
        "yara_scan_complete": True, "yara_scanned_files": 1,
        "yara_scanned_bytes": 2, "yara_matches": [], "blocked": False,
    })
    with pytest.raises(LiveArtifactScanError, match="integrity validation"):
        LiveArtifactScanner(image=IMAGE, runtime=tampered).scan(b"ok")


def test_scanner_fails_closed_when_yara_engine_is_missing_or_incomplete():
    fake = FakeRuntime(report={
        "scanner_version": "yara-static-inspector-0.2.0",
        "sha256": hashlib.sha256(b"payload").hexdigest(), "input_bytes": 7,
        "execution_performed": False, "extraction_performed": False,
        "findings": [], "yara_engine_available": False,
        "yara_engine_version": "ModuleNotFoundError", "yara_ruleset_sha256": "a" * 64,
        "yara_scan_complete": False, "yara_scanned_files": 0,
        "yara_scanned_bytes": 0, "yara_matches": [], "blocked": True,
    })
    with pytest.raises(LiveArtifactScanError, match="YARA scan incomplete"):
        LiveArtifactScanner(image=IMAGE, runtime=fake).scan(b"payload")


def test_scanner_rejects_nonzero_exit_and_malformed_json():
    with pytest.raises(LiveArtifactScanError, match="unsuccessfully"):
        LiveArtifactScanner(image=IMAGE, runtime=FakeRuntime(returncode=42)).scan(b"payload")

    class BrokenRuntime:
        def run_with_input(self, *_args, **_kwargs):
            return type("Result", (), {"returncode": 0, "stdout": "{", "stderr": ""})()

    with pytest.raises(LiveArtifactScanError, match="invalid JSON"):
        LiveArtifactScanner(image=IMAGE, runtime=BrokenRuntime()).scan(b"payload")


def test_static_inspector_does_not_extract_and_flags_zip_path_traversal():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("../escape.txt", "CHAIN2WIRE_YARA_TEST_FIXTURE_2026")
        zipped.writestr("safe/data.txt", "metadata only")
    payload = archive.getvalue()
    report = run_static(payload)
    assert report["sha256"] == hashlib.sha256(payload).hexdigest()
    assert report["archive_type"] == "zip"
    assert report["extraction_performed"] is False
    assert report["execution_performed"] is False
    assert report["blocked"] is True
    assert any(item["code"] == "unsafe_archive_path" for item in report["findings"])
    assert report["yara_scan_complete"] is False


def test_static_inspector_marks_opaque_file_as_not_a_benign_verdict():
    report = run_static(b"ELF-not-really-an-executable")
    assert report["archive_type"] == "opaque"
    if not HAS_YARA:
        assert report["status"] == "blocked"
    else:
        assert report["status"] == "requires_review"
        assert report["yara_scan_complete"] is True
    assert any(item["code"] == "unsupported_non_archive_format" for item in report["findings"])
    assert report["execution_performed"] is False
    assert report["extraction_performed"] is False


def test_static_inspector_rejects_oversized_input():
    report = run_static(b"x" * (16 * 1024 * 1024 + 1))
    assert report["status"] == "blocked"
    assert report["blocked"] is True
    assert report["yara_scan_complete"] is False


def test_yara_rules_match_a_synthetic_marker_when_engine_is_installed():
    if not HAS_YARA:
        pytest.skip("YARA is installed only in the pinned scanner container")
    report = run_static(b"CHAIN2WIRE_YARA_TEST_FIXTURE_2026")
    assert report["yara_engine_available"] is True
    assert report["yara_scan_complete"] is True
    assert any(item["rule"] == "Chain2Wire_Test_Fixture_Marker" for item in report["yara_matches"])
    assert report["execution_performed"] is False
    assert report["extraction_performed"] is False
