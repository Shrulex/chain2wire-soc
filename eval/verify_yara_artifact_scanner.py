"""Docker integration smoke test for the pinned YARA static scanner image."""
from __future__ import annotations

import io
import os
import zipfile
import sys
from pathlib import Path

# Support direct invocation from the repository root in CI and developer shells.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.live.artifact_sandbox import LiveArtifactScanner


def main() -> None:
    image = os.environ.get("CHAIN2WIRE_ARTIFACT_SCANNER_IMAGE", "").strip()
    if not image:
        raise SystemExit("CHAIN2WIRE_ARTIFACT_SCANNER_IMAGE must be a local sha256 image ID")

    scanner = LiveArtifactScanner(image=image, timeout_seconds=12)
    marker = b"CHAIN2WIRE_YARA_TEST_FIXTURE_2026"

    plain = scanner.scan(marker)
    assert plain["yara_engine_available"] is True
    assert plain["yara_scan_complete"] is True
    assert any(
        item["rule"] == "Chain2Wire_Test_Fixture_Marker" and item["test_only"] is True
        for item in plain["yara_matches"]
    )
    assert plain["execution_performed"] is False
    assert plain["extraction_performed"] is False

    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr("fixtures/marker.txt", marker)
    bundled = scanner.scan(archive.getvalue())
    assert bundled["archive_type"] == "zip"
    assert bundled["yara_scan_complete"] is True
    assert any(item["source"] == "fixtures/marker.txt" for item in bundled["yara_matches"])
    assert bundled["execution_performed"] is False
    assert bundled["extraction_performed"] is False

    heuristic = scanner.scan(
        b"powershell.exe -EncodedCommand RwBlAHQALQBEAGEAdABhAA=="
    )
    assert heuristic["yara_scan_complete"] is True
    assert any(
        item["rule"] == "Chain2Wire_Suspicious_PowerShell_Encoded_Content"
        and item["severity"] == "medium"
        and item["confidence"] == "low"
        for item in heuristic["yara_matches"]
    )
    assert heuristic["blocked"] is False
    print("YARA scanner smoke passed: synthetic marker, ZIP member, heuristic and execution isolation.")


if __name__ == "__main__":
    main()
