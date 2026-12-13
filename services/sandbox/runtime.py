"""Host-side Docker CLI adapter.

This controller runs outside worker containers on an ephemeral CI runner. The
Docker socket is never mounted into any worker or sinkhole container.
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class DockerCommandResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""


class DockerRuntimeError(RuntimeError):
    """Docker CLI was missing or returned an unexpected error."""


class DockerRuntime:
    def __init__(self, executable: str = "docker") -> None:
        self.executable = executable

    def available(self) -> bool:
        return shutil.which(self.executable) is not None

    def run(
        self,
        arguments: Sequence[str],
        *,
        timeout_seconds: float = 15.0,
    ) -> DockerCommandResult:
        if not arguments or any(not isinstance(item, str) for item in arguments):
            raise ValueError("Docker arguments must be a non-empty sequence of strings")
        try:
            completed = subprocess.run(
                [self.executable, *arguments],
                capture_output=True,
                text=True,
                check=False,
                timeout=timeout_seconds,
            )
        except FileNotFoundError as exc:
            raise DockerRuntimeError("Docker CLI is not installed on this runner") from exc
        return DockerCommandResult(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )

    def run_with_input(
        self,
        arguments: Sequence[str],
        payload: bytes,
        *,
        timeout_seconds: float = 15.0,
    ) -> DockerCommandResult:
        """Run a bounded Docker command with bytes delivered only on stdin."""
        if not arguments or any(not isinstance(item, str) for item in arguments):
            raise ValueError("Docker arguments must be a non-empty sequence of strings")
        if not isinstance(payload, bytes):
            raise TypeError("Docker stdin payload must be bytes")
        try:
            completed = subprocess.run(
                [self.executable, *arguments],
                input=payload,
                capture_output=True,
                text=False,
                check=False,
                timeout=timeout_seconds,
            )
        except FileNotFoundError as exc:
            raise DockerRuntimeError("Docker CLI is not installed on this runner") from exc
        return DockerCommandResult(
            returncode=completed.returncode,
            stdout=completed.stdout.decode("utf-8", errors="replace"),
            stderr=completed.stderr.decode("utf-8", errors="replace"),
        )

    def require(
        self,
        arguments: Sequence[str],
        *,
        timeout_seconds: float = 15.0,
    ) -> DockerCommandResult:
        result = self.run(arguments, timeout_seconds=timeout_seconds)
        if result.returncode != 0:
            safe_command = "docker " + " ".join(arguments[:4])
            detail = result.stderr.strip().splitlines()[-1:] or ["unknown Docker error"]
            raise DockerRuntimeError(f"{safe_command} failed: {detail[0][:300]}")
        return result
