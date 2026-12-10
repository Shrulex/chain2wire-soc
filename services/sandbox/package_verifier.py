"""Bounded Docker package-fixture verifier for authorized synthetic scenarios.

This module accepts only fixed fixture names; it does not accept arbitrary
commands, image names, mount paths, or user-supplied package archives.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from shared.schemas import InvariantResult, SandboxVerdict, VerificationVerdict
from services.sandbox.runtime import DockerCommandResult, DockerRuntime, DockerRuntimeError
from services.sandbox.trace import parse_connect_trace


class PackageFixture(str, Enum):
    BENIGN = "benign"
    EXTERNAL_CONNECT_ATTEMPT = "external_connect_attempt"
    SINKHOLE_CONNECT_ONLY = "sinkhole_connect_only"
    SINKHOLE_UPLOAD = "sinkhole_upload"
    TIMEOUT = "timeout"


SINKHOLE_FIXTURES = {
    PackageFixture.SINKHOLE_CONNECT_ONLY,
    PackageFixture.SINKHOLE_UPLOAD,
}
SCENARIO_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")


@dataclass(frozen=True, slots=True)
class SandboxLimits:
    memory_mb: int = 128
    cpus: float = 0.5
    pids: int = 32
    timeout_seconds: float = 5.0
    tmpfs_mb: int = 8
    max_file_bytes: int = 1_048_576

    def __post_init__(self) -> None:
        if not 16 <= self.memory_mb <= 512:
            raise ValueError("memory_mb must be between 16 and 512")
        if not 0.1 <= self.cpus <= 2.0:
            raise ValueError("cpus must be between 0.1 and 2.0")
        if not 4 <= self.pids <= 128:
            raise ValueError("pids must be between 4 and 128")
        if not 1 <= self.timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        if not 1 <= self.tmpfs_mb <= 32:
            raise ValueError("tmpfs_mb must be between 1 and 32")
        if not 4096 <= self.max_file_bytes <= 4_194_304:
            raise ValueError("max_file_bytes must be between 4096 and 4194304")


SINKHOLE_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _sinkhole_events(log_text: str) -> tuple[list[dict[str, Any]], bool]:
    """Return valid transfer records and whether any marked record was malformed."""
    events: list[dict[str, Any]] = []
    malformed = False
    for line in log_text.splitlines():
        marker = "SINKHOLE_EVENT "
        if not line.startswith(marker):
            continue
        try:
            event = json.loads(line[len(marker):])
        except json.JSONDecodeError:
            malformed = True
            continue
        if (
            isinstance(event, dict)
            and event.get("path") == "/upload"
            and type(event.get("bytes_received")) is int
            and 0 <= event["bytes_received"] <= 4096
            and isinstance(event.get("sha256"), str)
            and SINKHOLE_SHA256_RE.fullmatch(event["sha256"]) is not None
        ):
            events.append(event)
        else:
            malformed = True
    return events, malformed


def _sinkhole_connections(log_text: str) -> tuple[list[dict[str, Any]], bool]:
    """Return independent accepted-connection records from the sinkhole."""
    events: list[dict[str, Any]] = []
    malformed = False
    marker = "SINKHOLE_CONNECTION "
    for line in log_text.splitlines():
        if not line.startswith(marker):
            continue
        try:
            event = json.loads(line[len(marker):])
        except json.JSONDecodeError:
            malformed = True
            continue
        if (
            not isinstance(event, dict)
            or not isinstance(event.get("peer_ip"), str)
            or type(event.get("peer_port")) is not int
            or not 1 <= event["peer_port"] <= 65535
        ):
            malformed = True
            continue
        try:
            ipaddress.ip_address(event["peer_ip"])
        except ValueError:
            malformed = True
            continue
        events.append(event)
    return events, malformed


class DockerPackageVerifier:
    """Runs only baked-in fixtures under restrictive Docker runtime flags."""

    harness_version = "docker-package-verifier-0.1.1"

    def __init__(
        self,
        *,
        runtime: Any | None = None,
        image: str = "chain2wire-sandbox-worker:local",
        limits: SandboxLimits | None = None,
        evidence_dir: str | Path = "artifacts/sandbox",
    ) -> None:
        self.runtime = runtime or DockerRuntime()
        self.image = image
        self.limits = limits or SandboxLimits()
        self.evidence_dir = Path(evidence_dir)

    def build_image(self, context_dir: str | Path) -> None:
        context = Path(context_dir).resolve()
        dockerfile = context / "Dockerfile.worker"
        if not dockerfile.is_file():
            raise FileNotFoundError(f"sandbox Dockerfile not found: {dockerfile}")
        self.runtime.require(
            [
                "build",
                "--tag",
                self.image,
                "--file",
                str(dockerfile),
                str(context),
            ],
            timeout_seconds=120,
        )

    def _sinkhole_base_args(self) -> list[str]:
        return [
            "--read-only",
            "--cpus",
            "0.25",
            "--memory",
            "64m",
            "--pids-limit",
            "16",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges=true",
            "--user",
            "10001:10001",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,nodev,size=4m,uid=10001,gid=10001,mode=700",
        ]

    def _container_base_args(self) -> list[str]:
        return [
            "--read-only",
            "--cpus",
            str(self.limits.cpus),
            "--memory",
            f"{self.limits.memory_mb}m",
            "--pids-limit",
            str(self.limits.pids),
            "--cap-drop",
            "ALL",
            "--cap-add",
            "SYS_PTRACE",
            "--security-opt",
            "no-new-privileges=true",
            "--user",
            "10001:10001",
            "--tmpfs",
            (
                f"/tmp:rw,noexec,nosuid,nodev,size={self.limits.tmpfs_mb}m,"
                "uid=10001,gid=10001,mode=700"
            ),
            "--ulimit",
            "nofile=64:64",
            "--ulimit",
            f"fsize={self.limits.max_file_bytes}:{self.limits.max_file_bytes}",
            "--ulimit",
            "core=0:0",
        ]

    def _start_sinkhole_container(self, network_name: str, sinkhole_name: str) -> None:
        self.runtime.require(
            [
                "run",
                "--detach",
                "--name",
                sinkhole_name,
                "--network",
                network_name,
                "--network-alias",
                "sinkhole",
                *self._sinkhole_base_args(),
                "--entrypoint",
                "python",
                self.image,
                "-B",
                "/opt/sinkhole/server.py",
            ],
            timeout_seconds=15,
        )

    def _wait_for_sinkhole(self, sinkhole_name: str) -> str:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            result = self.runtime.run(
                ["logs", sinkhole_name],
                timeout_seconds=2,
            )
            if result.returncode == 0 and "SINKHOLE_READY" in result.stdout:
                return result.stdout
            time.sleep(0.1)
        raise DockerRuntimeError("controlled sinkhole did not become ready")

    def _worker_args(
        self,
        container_name: str,
        fixture: PackageFixture,
        network_name: str | None,
    ) -> list[str]:
        network = network_name or "none"
        return [
            "run",
            "--name",
            container_name,
            "--network",
            network,
            *self._container_base_args(),
            self.image,
            fixture.value,
        ]

    def verify(
        self,
        *,
        event_id: str,
        scenario_id: str,
        alert_id: str,
        fixture: PackageFixture,
    ) -> SandboxVerdict:
        if not all(
            isinstance(value, str) and value.strip()
            for value in (event_id, alert_id)
        ):
            raise ValueError("event_id and alert_id are required")
        if not isinstance(scenario_id, str) or not SCENARIO_ID_RE.fullmatch(scenario_id):
            raise ValueError(
                "scenario_id must contain only letters, digits, dot, underscore, colon, or hyphen"
            )
        fixture = PackageFixture(fixture)

        run_key = hashlib.sha256(
            f"{event_id}:{scenario_id}:{fixture.value}".encode("utf-8")
        ).hexdigest()[:16]
        worker_name = f"c2w-worker-{uuid.uuid4().hex[:12]}"
        sinkhole_name = f"c2w-sinkhole-{uuid.uuid4().hex[:12]}"
        network_name = (
            f"c2w-internal-{uuid.uuid4().hex[:12]}"
            if fixture in SINKHOLE_FIXTURES
            else None
        )

        started = time.monotonic()
        worker_result: DockerCommandResult | None = None
        timed_out = False
        trace_text = ""
        trace_available = False
        worker_stdout = ""
        worker_stderr = ""
        sinkhole_log = ""
        transfer_events: list[dict[str, Any]] = []
        connection_events: list[dict[str, Any]] = []
        sinkhole_connection_baseline = 0
        setup_error: str | None = None
        cleanup_errors: list[str] = []
        container_created = False
        sinkhole_created = False
        network_created = False

        with tempfile.TemporaryDirectory(prefix="c2w-sandbox-") as temporary:
            trace_path = Path(temporary) / "strace.log"
            try:
                if network_name:
                    self.runtime.require(
                        ["network", "create", "--internal", network_name],
                        timeout_seconds=10,
                    )
                    network_created = True
                    self._start_sinkhole_container(network_name, sinkhole_name)
                    sinkhole_created = True
                    ready_log = self._wait_for_sinkhole(sinkhole_name)
                    baseline_events, malformed_baseline = _sinkhole_connections(ready_log)
                    if malformed_baseline:
                        setup_error = "sinkhole readiness produced malformed connection evidence"
                    sinkhole_connection_baseline = len(baseline_events)

                args = self._worker_args(worker_name, fixture, network_name)
                try:
                    worker_result = self.runtime.run(
                        args,
                        timeout_seconds=self.limits.timeout_seconds + 3.0,
                    )
                    container_created = True
                    worker_stdout = worker_result.stdout
                    worker_stderr = worker_result.stderr
                except subprocess.TimeoutExpired:
                    timed_out = True
                    container_created = True
                    kill_result = self.runtime.run(
                        ["kill", worker_name],
                        timeout_seconds=5,
                    )
                    if kill_result.returncode != 0:
                        setup_error = "Docker could not stop the timed-out worker"

                worker_logs = self.runtime.run(
                    ["logs", worker_name],
                    timeout_seconds=5,
                )
                if worker_logs.returncode != 0:
                    setup_error = "could not retrieve worker logs for strace evidence"
                else:
                    combined_logs = "\n".join(
                        part for part in (worker_logs.stdout, worker_logs.stderr) if part
                    )
                    if "CHAIN2WIRE_STRACE_BEGIN" not in combined_logs:
                        setup_error = "strace startup marker missing from worker logs"
                    else:
                        trace_available = True
                        trace_lines = [
                            line for line in combined_logs.splitlines()
                            if "connect(" in line
                        ]
                        trace_text = "\n".join(trace_lines)
                        if trace_text:
                            trace_text += "\n"
                        trace_path.write_text(trace_text, encoding="utf-8")
                        worker_stdout = "\n".join(
                            line for line in combined_logs.splitlines()
                            if line != "CHAIN2WIRE_STRACE_BEGIN" and "connect(" not in line
                        )
                    worker_stderr = worker_logs.stderr or worker_stderr

                if sinkhole_created:
                    sinkhole_result = self.runtime.run(
                        ["logs", sinkhole_name],
                        timeout_seconds=5,
                    )
                    if sinkhole_result.returncode != 0:
                        setup_error = "could not retrieve independent sinkhole byte evidence"
                    else:
                        sinkhole_log = sinkhole_result.stdout
                        transfer_events, malformed_transfer_evidence = _sinkhole_events(
                            sinkhole_log
                        )
                        all_connection_events, malformed_connection_evidence = _sinkhole_connections(
                            sinkhole_log
                        )
                        connection_events = all_connection_events[sinkhole_connection_baseline:]
                        if malformed_transfer_evidence:
                            setup_error = "sinkhole produced malformed transfer evidence"
                        elif malformed_connection_evidence:
                            setup_error = "sinkhole produced malformed connection evidence"
            except (DockerRuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                setup_error = f"{type(exc).__name__}: {str(exc)[:300]}"
            finally:
                if container_created:
                    try:
                        result = self.runtime.run(
                            ["rm", "-f", worker_name],
                            timeout_seconds=5,
                        )
                        if result.returncode != 0:
                            cleanup_errors.append("worker cleanup failed")
                    except Exception:
                        cleanup_errors.append("worker cleanup raised an error")
                if sinkhole_created:
                    try:
                        result = self.runtime.run(
                            ["rm", "-f", sinkhole_name],
                            timeout_seconds=5,
                        )
                        if result.returncode != 0:
                            cleanup_errors.append("sinkhole cleanup failed")
                    except Exception:
                        cleanup_errors.append("sinkhole cleanup raised an error")
                if network_created and network_name:
                    try:
                        result = self.runtime.run(
                            ["network", "rm", network_name],
                            timeout_seconds=5,
                        )
                        if result.returncode != 0:
                            cleanup_errors.append("internal network cleanup failed")
                    except Exception:
                        cleanup_errors.append("internal network cleanup raised an error")

            observations = parse_connect_trace(trace_text)
            attempted = [item.endpoint for item in observations]
            successful = [item.endpoint for item in observations if item.succeeded]
            if connection_events:
                for item in observations:
                    if item.endpoint.endswith(":8765") and item.endpoint not in successful:
                        successful.append(item.endpoint)
            transferred_bytes = sum(
                item["bytes_received"] for item in transfer_events
            )
            execution_ms = int((time.monotonic() - started) * 1000)

            if timed_out:
                verdict = VerificationVerdict.TIMEOUT
                error_summary = "worker exceeded the configured wall-clock deadline"
            elif setup_error:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = setup_error
            elif cleanup_errors:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = "; ".join(cleanup_errors)
            elif worker_result is None:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = "worker did not return a process result"
            elif worker_result.returncode != 0:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = f"worker exited with status {worker_result.returncode}"
            elif not trace_available:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = "strace evidence file was not produced"
            elif fixture == PackageFixture.EXTERNAL_CONNECT_ATTEMPT and (
                not attempted or successful
            ):
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = (
                    "expected a denied external connect attempt under network=none"
                )
            elif fixture == PackageFixture.SINKHOLE_CONNECT_ONLY and not successful:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = "expected successful sinkhole connection was not observed"
            elif fixture == PackageFixture.SINKHOLE_CONNECT_ONLY and transferred_bytes > 0:
                # A supposedly connect-only fixture that sends bytes is still a
                # confirmed transfer and must not be reported as benign.
                verdict = VerificationVerdict.PASS_EXPLOIT
                error_summary = None
            elif fixture == PackageFixture.SINKHOLE_UPLOAD and not successful:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = (
                    "sinkhole upload scenario could not establish a successful sinkhole connection"
                )
            elif fixture == PackageFixture.SINKHOLE_UPLOAD and transferred_bytes <= 0:
                verdict = VerificationVerdict.HARNESS_ERROR
                error_summary = "expected positive sinkhole upload evidence was not recorded"
            elif fixture == PackageFixture.SINKHOLE_UPLOAD:
                verdict = VerificationVerdict.PASS_EXPLOIT
                error_summary = None
            else:
                verdict = VerificationVerdict.NO_EXPLOIT
                error_summary = None

            invariant = InvariantResult(
                invariant_id="no_unapproved_sinkhole_transfer",
                description=(
                    "No application bytes should be transferred to the controlled "
                    "sinkhole during the package-hook scenario."
                ),
                passed=transferred_bytes == 0,
                before_value="0",
                after_value=str(transferred_bytes),
            )
            run_dir = self.evidence_dir / run_key
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "strace.log").write_text(trace_text, encoding="utf-8")
            (run_dir / "worker.stdout.txt").write_text(
                worker_stdout, encoding="utf-8"
            )
            (run_dir / "worker.stderr.txt").write_text(
                worker_stderr, encoding="utf-8"
            )
            (run_dir / "sinkhole.events.jsonl").write_text(
                "".join(
                    json.dumps(item, sort_keys=True) + "\n"
                    for item in transfer_events
                ),
                encoding="utf-8",
            )
            (run_dir / "sinkhole.connections.jsonl").write_text(
                "".join(
                    json.dumps(item, sort_keys=True) + "\n"
                    for item in connection_events
                ),
                encoding="utf-8",
            )

            result = SandboxVerdict(
                event_id=event_id,
                scenario_id=scenario_id,
                alert_id=alert_id,
                sandbox_type="docker_strace_package_fixture",
                verdict=verdict,
                harness_version=self.harness_version,
                exit_code=137 if timed_out else (
                    worker_result.returncode if worker_result else None
                ),
                timed_out=timed_out,
                execution_ms=execution_ms,
                attempted_connections=attempted,
                successful_connections=successful,
                transferred_bytes=transferred_bytes,
                syscalls_observed=["connect"] if observations else [],
                invariant_results=[invariant],
                evidence_refs=[
                    f"sandbox://{run_key}/strace.log",
                    f"sandbox://{run_key}/worker.stdout.txt",
                    f"sandbox://{run_key}/sinkhole.events.jsonl",
                    f"sandbox://{run_key}/sinkhole.connections.jsonl",
                ],
                error_summary=error_summary,
            )
            (run_dir / "verdict.json").write_text(
                result.model_dump_json(indent=2) + "\n",
                encoding="utf-8",
            )
            return result
