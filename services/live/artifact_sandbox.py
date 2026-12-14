"""Opt-in, non-executing YARA and archive-metadata inspection.

The Docker container shares the host kernel; this is a bounded static scanner,
not a hostile-code execution sandbox or an escape-proof isolation boundary.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from typing import Any

from services.sandbox.runtime import DockerRuntime, DockerRuntimeError


IMAGE_DIGEST_RE = re.compile(r"^(?:[A-Za-z0-9./_-]+@)?sha256:[0-9a-f]{64}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_INPUT_BYTES = 16 * 1024 * 1024
FORBIDDEN_ARGUMENTS = {
    "--mount", "-v", "--volume", "--privileged", "--cap-add",
    "--publish", "-p", "--network=host",
}


class LiveArtifactScanError(RuntimeError):
    """The static artifact scanner could not produce trustworthy output."""


class LiveArtifactScanner:
    def __init__(
        self,
        *,
        image: str,
        runtime: Any | None = None,
        max_input_bytes: int = 16 * 1024 * 1024,
        memory_mb: int = 128,
        cpus: float = 0.5,
        pids_limit: int = 32,
        timeout_seconds: float = 8.0,
    ) -> None:
        if not isinstance(image, str) or not IMAGE_DIGEST_RE.fullmatch(image):
            raise ValueError("scanner image must be pinned by an immutable sha256 image ID or registry digest")
        if not 1024 <= max_input_bytes <= 16 * 1024 * 1024:
            raise ValueError("max_input_bytes must be between 1 KiB and 16 MiB")
        if not 32 <= memory_mb <= 256:
            raise ValueError("memory_mb must be between 32 and 256")
        if not 0.1 <= cpus <= 1.0:
            raise ValueError("cpus must be between 0.1 and 1.0")
        if not 8 <= pids_limit <= 64:
            raise ValueError("pids_limit must be between 8 and 64")
        if not 1 <= timeout_seconds <= 15:
            raise ValueError("timeout_seconds must be between 1 and 15")
        self.image = image
        self.runtime = runtime or DockerRuntime()
        self.max_input_bytes = max_input_bytes
        self.memory_mb = memory_mb
        self.cpus = cpus
        self.pids_limit = pids_limit
        self.timeout_seconds = timeout_seconds

    def _arguments(self) -> list[str]:
        # The image owns its ENTRYPOINT; the command line only supplies stdin.
        args = [
            "run", "--rm", "--interactive", "--network", "none",
            "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges=true",
            "--user", "65532:65532",
            "--pids-limit", str(self.pids_limit),
            "--memory", f"{self.memory_mb}m",
            "--cpus", str(self.cpus),
            "--ulimit", "nofile=64:64",
            "--ulimit", "fsize=16777216:16777216",
            "--ulimit", "core=0:0",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=8m,uid=65532,gid=65532,mode=700",
            "--log-driver", "none",
            self.image,
        ]
        for arg in args:
            if arg in FORBIDDEN_ARGUMENTS or arg.startswith("--mount=") or arg.startswith("--volume="):
                raise AssertionError("unsafe Docker option was added to the artifact scanner")
        return args

    def scan(self, payload: bytes) -> dict[str, Any]:
        if not isinstance(payload, bytes) or not payload:
            raise ValueError("artifact must be non-empty bytes")
        if len(payload) > self.max_input_bytes:
            raise ValueError("artifact exceeds the configured input size bound")
        expected_sha256 = hashlib.sha256(payload).hexdigest()
        try:
            result = self.runtime.run_with_input(
                self._arguments(),
                payload,
                timeout_seconds=self.timeout_seconds,
            )
        except (DockerRuntimeError, OSError, TimeoutError, subprocess.TimeoutExpired) as exc:
            raise LiveArtifactScanError("bounded static artifact inspection did not complete") from exc
        if result.returncode != 0:
            raise LiveArtifactScanError("static artifact scanner exited unsuccessfully")
        try:
            report = json.loads(result.stdout)
        except (json.JSONDecodeError, TypeError) as exc:
            raise LiveArtifactScanError("static artifact scanner returned invalid JSON") from exc
        if (
            not isinstance(report, dict)
            or report.get("scanner_version") != "yara-static-inspector-0.2.0"
            or report.get("sha256") != expected_sha256
            or report.get("input_bytes") != len(payload)
            or report.get("execution_performed") is not False
            or report.get("extraction_performed") is not False
            or not isinstance(report.get("findings"), list)
            or not isinstance(report.get("yara_matches"), list)
            or type(report.get("blocked")) is not bool
            or type(report.get("yara_engine_available")) is not bool
            or type(report.get("yara_scan_complete")) is not bool
            or not isinstance(report.get("yara_engine_version"), str)
            or not SHA256_RE.fullmatch(str(report.get("yara_ruleset_sha256") or ""))
            or type(report.get("yara_scanned_files")) is not int
            or type(report.get("yara_scanned_bytes")) is not int
            or report.get("yara_scanned_files") < 0
            or not 0 <= report.get("yara_scanned_bytes") <= MAX_INPUT_BYTES
        ):
            raise LiveArtifactScanError("static artifact scanner output failed integrity validation")
        # Never convert missing rules, budget exhaustion, or a timeout into a
        # no-match result. The caller must treat this as unavailable/blocked.
        if not report["yara_engine_available"] or not report["yara_scan_complete"]:
            raise LiveArtifactScanError("YARA scan incomplete; refusing to emit a no-match result")
        return report
