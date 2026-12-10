import ipaddress
import json
import subprocess
from pathlib import Path

import pytest

from services.sandbox.package_verifier import (
    DockerPackageVerifier,
    PackageFixture,
    SandboxLimits,
    _sinkhole_connections,
)
from services.sandbox.runtime import DockerCommandResult, DockerRuntimeError
from shared.schemas import VerificationVerdict


PENDING_SINKHOLE_TRACE = (
    'connect(3, {sa_family=AF_INET, sin_port=htons(8765), '
    'sin_addr=inet_addr("172.19.0.2")}, 16) = -1 EINPROGRESS '
    '(Operation now in progress)\n'
)
DENIED_TRACE = (
    'connect(3, {sa_family=AF_INET, sin_port=htons(4444), '
    'sin_addr=inet_addr("203.0.113.8")}, 16) = -1 ENETUNREACH '
    '(Network is unreachable)\n'
)


class FakeDockerRuntime:
    def __init__(
        self,
        fixture: PackageFixture,
        *,
        fail_sinkhole_capture=False,
        emit_sinkhole_event: bool | None = None,
        sinkhole_digest: str = "a" * 64,
        sinkhole_bytes: int = 39,
        emit_sinkhole_connection: bool = True,
    ):
        self.fixture = fixture
        self.fail_sinkhole_capture = fail_sinkhole_capture
        self.emit_sinkhole_event = (
            fixture == PackageFixture.SINKHOLE_UPLOAD
            if emit_sinkhole_event is None
            else emit_sinkhole_event
        )
        self.sinkhole_digest = sinkhole_digest
        self.sinkhole_bytes = sinkhole_bytes
        self.emit_sinkhole_connection = emit_sinkhole_connection
        self.sinkhole_log_calls = 0
        self.worker_started = False
        self.calls = []
        self.worker_name = None
        self.sinkhole_name = None

    def require(self, args, *, timeout_seconds=15.0):
        result = self.run(args, timeout_seconds=timeout_seconds)
        if result.returncode != 0:
            raise DockerRuntimeError("fake Docker command failed")
        return result

    def run(self, args, *, timeout_seconds=15.0):
        args = list(args)
        self.calls.append(args)

        if args[:3] == ["network", "create", "--internal"]:
            return DockerCommandResult(0, "network-id")
        if args[:2] == ["run", "--detach"]:
            self.sinkhole_name = args[args.index("--name") + 1]
            return DockerCommandResult(0, "sinkhole-id")
        if args[:2] == ["logs", self.sinkhole_name]:
            self.sinkhole_log_calls += 1
            if self.fail_sinkhole_capture and self.sinkhole_log_calls > 1:
                return DockerCommandResult(1, "", "synthetic log failure")
            log = "SINKHOLE_READY\n"
            if (
                self.worker_started
                and self.emit_sinkhole_connection
                and self.fixture in {
                    PackageFixture.SINKHOLE_CONNECT_ONLY,
                    PackageFixture.SINKHOLE_UPLOAD,
                }
            ):
                connection = {"peer_ip": "172.19.0.3", "peer_port": 43210}
                log += "SINKHOLE_CONNECTION " + json.dumps(connection, sort_keys=True) + "\n"
            if self.emit_sinkhole_event:
                event = {
                    "path": "/upload",
                    "bytes_received": self.sinkhole_bytes,
                    "sha256": self.sinkhole_digest,
                }
                log += "SINKHOLE_EVENT " + json.dumps(event, sort_keys=True) + "\n"
            return DockerCommandResult(0, log)
        if args and args[0] == "run" and "--name" in args:
            self.worker_name = args[args.index("--name") + 1]
            self.worker_started = True
            if self.fixture == PackageFixture.TIMEOUT:
                raise subprocess.TimeoutExpired("docker run", timeout_seconds)
            return DockerCommandResult(0, "worker completed")
        if args and args[0] == "kill":
            return DockerCommandResult(0, "killed")
        if args[:2] == ["logs", self.worker_name]:
            trace = (
                PENDING_SINKHOLE_TRACE
                if self.fixture in {
                    PackageFixture.SINKHOLE_CONNECT_ONLY,
                    PackageFixture.SINKHOLE_UPLOAD,
                }
                else DENIED_TRACE
                if self.fixture == PackageFixture.EXTERNAL_CONNECT_ATTEMPT
                else ""
            )
            return DockerCommandResult(
                0,
                "CHAIN2WIRE_STRACE_BEGIN\n" + trace + "synthetic fixture output\n",
            )
        if args[:2] == ["rm", "-f"]:
            return DockerCommandResult(0, "removed")
        if args[:2] == ["network", "rm"]:
            return DockerCommandResult(0, "removed")
        raise AssertionError(f"unexpected Docker invocation: {args}")


def run_fixture(
    tmp_path,
    fixture,
    *,
    fail_sinkhole_capture=False,
    emit_sinkhole_event: bool | None = None,
    sinkhole_digest: str = "a" * 64,
    sinkhole_bytes: int = 39,
    emit_sinkhole_connection: bool = True,
):
    runtime = FakeDockerRuntime(
        fixture,
        fail_sinkhole_capture=fail_sinkhole_capture,
        emit_sinkhole_event=emit_sinkhole_event,
        sinkhole_digest=sinkhole_digest,
        sinkhole_bytes=sinkhole_bytes,
        emit_sinkhole_connection=emit_sinkhole_connection,
    )
    verifier = DockerPackageVerifier(
        runtime=runtime,
        evidence_dir=tmp_path / "evidence",
    )
    result = verifier.verify(
        event_id="event-001",
        scenario_id="scenario-001",
        alert_id="alert-001",
        fixture=fixture,
    )
    return result, runtime


def test_sinkhole_connection_parser_rejects_invalid_peer_metadata():
    events, malformed = _sinkhole_connections(
        'SINKHOLE_CONNECTION {"peer_ip":"999.999.999.999","peer_port":0}\\n'
    )
    assert events == []
    assert malformed is True


def test_benign_fixture_with_empty_strace_log_is_valid_no_exploit(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.BENIGN)

    assert result.verdict == VerificationVerdict.NO_EXPLOIT
    assert result.attempted_connections == []
    assert result.transferred_bytes == 0
    worker_call = next(call for call in runtime.calls if call[0] == "run" and "--name" in call)
    assert "--network" in worker_call
    assert worker_call[worker_call.index("--network") + 1] == "none"


def test_external_connect_attempt_is_not_successful_exfiltration(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.EXTERNAL_CONNECT_ATTEMPT)

    assert result.verdict == VerificationVerdict.NO_EXPLOIT
    assert result.attempted_connections == ["203.0.113.8:4444"]
    assert result.successful_connections == []
    assert result.transferred_bytes == 0


def test_successful_connection_without_application_bytes_is_not_exfiltration(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.SINKHOLE_CONNECT_ONLY)

    assert result.verdict == VerificationVerdict.NO_EXPLOIT
    assert result.successful_connections == ["172.19.0.2:8765"]
    assert result.transferred_bytes == 0


def test_missing_sinkhole_byte_logs_are_harness_error(tmp_path):
    result, runtime = run_fixture(
        tmp_path,
        PackageFixture.SINKHOLE_UPLOAD,
        fail_sinkhole_capture=True,
    )

    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert "independent sinkhole byte evidence" in result.error_summary
    assert any(call[:2] == ["network", "rm"] for call in runtime.calls)


def test_sinkhole_observed_bytes_are_required_for_pass_exploit(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.SINKHOLE_UPLOAD)

    assert result.verdict == VerificationVerdict.PASS_EXPLOIT
    assert result.successful_connections == ["172.19.0.2:8765"]
    assert result.transferred_bytes == 39
    assert result.invariant_results[0].passed is False
    evidence_files = list((tmp_path / "evidence").rglob("verdict.json"))
    assert len(evidence_files) == 1
    saved = json.loads(evidence_files[0].read_text(encoding="utf-8"))
    assert saved["verdict"] == "PASS_EXPLOIT"


def test_connect_in_progress_requires_sinkhole_accept_evidence(tmp_path):
    result, _runtime = run_fixture(
        tmp_path,
        PackageFixture.SINKHOLE_CONNECT_ONLY,
        emit_sinkhole_connection=False,
    )

    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert result.successful_connections == []
    assert "successful sinkhole connection" in result.error_summary


def test_sinkhole_upload_without_transfer_event_is_harness_error(tmp_path):
    result, runtime = run_fixture(
        tmp_path,
        PackageFixture.SINKHOLE_UPLOAD,
        emit_sinkhole_event=False,
    )

    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert "positive sinkhole upload evidence" in result.error_summary


def test_sinkhole_upload_with_malformed_digest_is_harness_error(tmp_path):
    result, runtime = run_fixture(
        tmp_path,
        PackageFixture.SINKHOLE_UPLOAD,
        sinkhole_digest="synthetic",
    )

    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert "malformed transfer evidence" in result.error_summary


def test_connect_only_fixture_with_observed_bytes_is_not_dismissed(tmp_path):
    result, runtime = run_fixture(
        tmp_path,
        PackageFixture.SINKHOLE_CONNECT_ONLY,
        emit_sinkhole_event=True,
    )

    assert result.verdict == VerificationVerdict.PASS_EXPLOIT
    assert result.transferred_bytes == 39
    assert result.invariant_results[0].passed is False


def test_timeout_is_not_collapsed_into_no_exploit(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.TIMEOUT)

    assert result.verdict == VerificationVerdict.TIMEOUT
    assert result.timed_out is True
    assert result.exit_code == 137
    assert any(call[0] == "kill" for call in runtime.calls)


def test_worker_has_no_host_mount_or_docker_socket_and_uses_limits(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.BENIGN)
    worker_call = next(call for call in runtime.calls if call[0] == "run" and "--name" in call)

    assert "--read-only" in worker_call
    assert "--cap-drop" in worker_call
    assert worker_call[worker_call.index("--cap-drop") + 1] == "ALL"
    assert "--cap-add" in worker_call
    assert worker_call[worker_call.index("--cap-add") + 1] == "SYS_PTRACE"
    assert "--pids-limit" in worker_call
    assert "--memory" in worker_call
    assert "--cpus" in worker_call
    assert "--tmpfs" in worker_call
    assert "--privileged" not in worker_call
    assert "--mount" not in worker_call
    assert "-v" not in worker_call
    assert not any("/var/run/docker.sock" in arg for arg in worker_call)


def test_sinkhole_network_is_internal_only_and_has_no_published_ports(tmp_path):
    result, runtime = run_fixture(tmp_path, PackageFixture.SINKHOLE_UPLOAD)
    create_call = next(call for call in runtime.calls if call[:2] == ["network", "create"])
    worker_call = next(call for call in runtime.calls if call[0] == "run" and "--name" in call)

    assert "--internal" in create_call
    assert "--network" in worker_call
    assert "none" not in worker_call[worker_call.index("--network") + 1]
    assert "-p" not in worker_call
    assert "--publish" not in worker_call
    sinkhole_call = next(
        call for call in runtime.calls
        if call[:2] == ["run", "--detach"]
    )
    assert "--cap-drop" in sinkhole_call
    assert sinkhole_call[sinkhole_call.index("--cap-drop") + 1] == "ALL"
    assert "--cap-add" not in sinkhole_call
    assert "-p" not in sinkhole_call
    assert "--publish" not in sinkhole_call


def test_scenario_id_cannot_be_used_for_path_traversal(tmp_path):
    verifier = DockerPackageVerifier(
        runtime=FakeDockerRuntime(PackageFixture.BENIGN),
        evidence_dir=tmp_path,
    )
    with pytest.raises(ValueError, match="scenario_id"):
        verifier.verify(
            event_id="event-001",
            scenario_id="../../outside",
            alert_id="alert-001",
            fixture=PackageFixture.BENIGN,
        )


def test_sandbox_limits_reject_unsafe_values():
    with pytest.raises(ValueError):
        SandboxLimits(memory_mb=0)
    with pytest.raises(ValueError):
        SandboxLimits(cpus=8)
    with pytest.raises(ValueError):
        SandboxLimits(pids=10000)


@pytest.mark.skipif(
    __import__("os").environ.get("CHAIN2WIRE_DOCKER_INTEGRATION") != "1",
    reason="requires an ephemeral Linux runner with Docker; enabled in M4 integration workflow",
)
@pytest.mark.parametrize(
    ("fixture", "expected"),
    [
        (PackageFixture.BENIGN, VerificationVerdict.NO_EXPLOIT),
        (PackageFixture.EXTERNAL_CONNECT_ATTEMPT, VerificationVerdict.NO_EXPLOIT),
        (PackageFixture.SINKHOLE_CONNECT_ONLY, VerificationVerdict.NO_EXPLOIT),
        (PackageFixture.SINKHOLE_UPLOAD, VerificationVerdict.PASS_EXPLOIT),
        (PackageFixture.TIMEOUT, VerificationVerdict.TIMEOUT),
    ],
)
def test_real_docker_sandbox_smoke(tmp_path, fixture, expected):
    import os

    verifier = DockerPackageVerifier(
        image=os.environ["CHAIN2WIRE_DOCKER_IMAGE"],
        evidence_dir=os.environ.get("CHAIN2WIRE_EVIDENCE_DIR", "artifacts/sandbox"),
    )
    result = verifier.verify(
        event_id=f"ci-docker-{fixture.value}",
        scenario_id=f"ci-docker-{fixture.value}",
        alert_id=f"ci-docker-{fixture.value}",
        fixture=fixture,
    )
    assert result.verdict == expected
    assert result.evidence_refs
    if fixture == PackageFixture.BENIGN:
        assert result.attempted_connections == []
        assert result.transferred_bytes == 0
    elif fixture == PackageFixture.EXTERNAL_CONNECT_ATTEMPT:
        assert result.attempted_connections == ["203.0.113.8:4444"]
        assert result.successful_connections == []
        assert result.transferred_bytes == 0
    elif fixture in {
        PackageFixture.SINKHOLE_CONNECT_ONLY,
        PackageFixture.SINKHOLE_UPLOAD,
    }:
        assert len(result.successful_connections) == 1
        host, port = result.successful_connections[0].rsplit(":", 1)
        assert ipaddress.ip_address(host).is_private
        assert port == "8765"
        assert result.attempted_connections == result.successful_connections
        if fixture == PackageFixture.SINKHOLE_CONNECT_ONLY:
            assert result.transferred_bytes == 0
        else:
            assert result.transferred_bytes > 0
    elif fixture == PackageFixture.TIMEOUT:
        assert result.timed_out is True
