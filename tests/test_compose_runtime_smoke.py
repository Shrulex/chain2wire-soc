from __future__ import annotations

import io
import json
import stat
import subprocess

import pytest

from eval.verify_compose_runtime import (
    _compose_prefix,
    _compose_service_action,
    _consumer_group_rebalance_probe_command,
    _consumer_group_rebalance_probe_script,
    _exercise_consumer_group_rebalance,
    _exercise_redpanda_outage,
    _exercise_worker_backlog_drain,
    _wait_for_worker_failure,
    _validate_incident_evidence_links,
)
from eval.create_compose_smoke_env import create
from eval.verify_compose_runtime import make_ci_jwt, read_dotenv
from shared.jwt_rbac import load_jwt_keys, verify_soc_jwt



def test_incident_evidence_links_require_event_ids_and_content_addressed_objects():
    evidence = [
        {
            "event_id": "telemetry-1",
            "evidence_role": "security_telemetry",
            "event_type": "security_telemetry",
            "raw_bucket": "chain2wire-live-raw",
            "raw_object_key": "LIVE/raw/sha256/ab/" + "a" * 64,
            "raw_sha256": "a" * 64,
        },
        {
            "event_id": "zeek-1",
            "evidence_role": "zeek_connection",
            "event_type": "zeek_connection",
            "raw_bucket": "chain2wire-live-raw",
            "raw_object_key": "LIVE/raw/sha256/bc/" + "b" * 64,
            "raw_sha256": "b" * 64,
        },
    ]
    assert _validate_incident_evidence_links(
        evidence, required_event_ids={"telemetry-1", "zeek-1"}
    ) == {"telemetry-1", "zeek-1"}

    with pytest.raises(RuntimeError, match="omitted required context event IDs"):
        _validate_incident_evidence_links(evidence[:1], required_event_ids={"zeek-1"})

    broken = [dict(evidence[0], raw_object_key="LIVE/raw/sha256/ab/" + "c" * 64)]
    with pytest.raises(RuntimeError, match="does not bind to its SHA-256"):
        _validate_incident_evidence_links(broken)

    duplicate = [evidence[0], dict(evidence[0])]
    with pytest.raises(RuntimeError, match="duplicate event_id"):
        _validate_incident_evidence_links(duplicate)


def test_compose_env_generator_replaces_placeholders_and_links_demo_database_credentials(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.demo.example").write_text(
        "\n".join([
            "NEO4J_PASSWORD=unused-demo-placeholder",
            "EVENT_DATABASE_ENCRYPTION_KEY=" + "0" * 64,
            "SOC_DATABASE_ENCRYPTION_KEY=" + "1" * 64,
            "SOC_API_TOKEN=replace_with_secret",
            "SOC_API_READ_TOKEN=replace_with_other_secret",
            "DEMO_POSTGRES_DB=chain2wire_demo",
            "DEMO_POSTGRES_RUNTIME_USER=chain2wire_demo_app",
            "DEMO_POSTGRES_RUNTIME_PASSWORD=replace_with_runtime_password",
            "DEMO_DATABASE_URL=postgresql://chain2wire_demo_app:replace_with_runtime_password@demo-postgres:5432/chain2wire_demo",
            "KAFKA_CERT_GID=1000",
        ]) + "\n",
        encoding="utf-8",
    )

    generated = create("demo")
    values = read_dotenv(str(generated))

    assert stat.S_IMODE(generated.stat().st_mode) == 0o600
    assert values["NEO4J_PASSWORD"] != "unused-demo-placeholder"
    assert values["EVENT_DATABASE_ENCRYPTION_KEY"] != "0" * 64
    assert values["SOC_DATABASE_ENCRYPTION_KEY"] != "1" * 64
    assert values["SOC_API_TOKEN"] != values["SOC_API_READ_TOKEN"]
    assert values["DEMO_DATABASE_URL"] == (
        "postgresql://chain2wire_demo_app:"
        + values["DEMO_POSTGRES_RUNTIME_PASSWORD"]
        + "@demo-postgres:5432/chain2wire_demo"
    )
    assert values["KAFKA_CERT_GID"].isdigit()
    assert not any("replace_with_" in value or value.startswith("unused-") for value in values.values())


def test_compose_live_smoke_jwt_is_valid_for_only_the_requested_live_role(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.live.example").write_text(
        "\n".join([
            "SOC_JWT_SIGNING_KEYS=" + json.dumps({"live-k1": "replace_with_signing_secret"}),
            "SOC_JWT_ISSUER=https://identity.example.com/",
            "SOC_JWT_AUDIENCE=chain2wire-live",
            "KAFKA_CERT_GID=1000",
        ]) + "\n",
        encoding="utf-8",
    )
    generated = create("live")
    settings = read_dotenv(str(generated))
    token = make_ci_jwt("Ingestor", settings)

    principal = verify_soc_jwt(
        token,
        tenant_id="LIVE",
        issuer=settings["SOC_JWT_ISSUER"],
        audience=settings["SOC_JWT_AUDIENCE"],
        allowed_roles=("Admin", "Ingestor"),
        keys=load_jwt_keys(settings),
    )
    assert principal.tenant_id == "LIVE"
    assert principal.role == "Ingestor"
    assert principal.subject == "chain2wire-compose-ci"


def test_outage_fault_injection_is_confined_to_the_selected_mode(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "eval.verify_compose_runtime.subprocess.run",
        lambda command, **kwargs: calls.append((command, kwargs)) or type(
            "Completed", (), {"returncode": 0, "stdout": "", "stderr": ""}
        )(),
    )

    _compose_service_action("demo", "pause", "demo-worker")
    assert calls[0][0][-2:] == ["pause", "demo-worker"]
    assert calls[0][0][calls[0][0].index("--profile") + 1] == "demo"

    _compose_service_action("live", "stop", "live-minio")
    assert calls[-1][0][-2:] == ["stop", "live-minio"]
    assert calls[-1][0][calls[-1][0].index("--profile") + 1] == "live"

    with pytest.raises(ValueError, match="selected mode"):
        _compose_service_action("demo", "stop", "live-postgres")
    with pytest.raises(ValueError, match="selected mode"):
        _compose_service_action("demo", "stop", "live-minio")
    with pytest.raises(ValueError, match="selected mode"):
        _compose_service_action("live", "stop", "demo-worker")
    with pytest.raises(ValueError, match="selected mode"):
        _compose_service_action("demo", "stop", "unknown-broker")
    with pytest.raises(ValueError, match="unsupported"):
        _compose_service_action("live", "kill", "live-worker")


def test_redpanda_fault_injection_is_confined_to_the_selected_compose_project(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "eval.verify_compose_runtime.subprocess.run",
        lambda command, **kwargs: calls.append((command, kwargs)) or type(
            "Completed", (), {"returncode": 0, "stdout": "", "stderr": ""}
        )(),
    )

    _compose_service_action("demo", "stop", "redpanda")
    command = calls[-1][0]
    assert command[-2:] == ["stop", "redpanda"]
    assert command[command.index("--project-name") + 1] == "chain2wire-demo-ci"
    assert command[command.index("--profile") + 1] == "demo"

    _compose_service_action("live", "start", "redpanda")
    command = calls[-1][0]
    assert command[-2:] == ["start", "redpanda"]
    assert command[command.index("--project-name") + 1] == "chain2wire-live-ci"
    assert command[command.index("--profile") + 1] == "live"


def test_consumer_group_probe_reuses_selected_worker_identity_and_disables_commits():
    demo = _consumer_group_rebalance_probe_command("demo")
    live = _consumer_group_rebalance_probe_command("live")
    abrupt = _consumer_group_rebalance_probe_command("live", member_loss="abrupt")
    probe = _consumer_group_rebalance_probe_script()

    assert demo[demo.index("--project-name") + 1] == "chain2wire-demo-ci"
    assert demo[-5:] == [
        "demo", "chain2wire.demo.events.v1", "chain2wire-demo-worker-v1", "90", "graceful"
    ]
    assert live[live.index("--project-name") + 1] == "chain2wire-live-ci"
    assert live[-5:] == [
        "live", "chain2wire.live.events.v1", "chain2wire-live-worker-v1", "90", "graceful"
    ]
    assert abrupt[-5:] == [
        "live", "chain2wire.live.events.v1", "chain2wire-live-worker-v1", "90", "abrupt"
    ]
    assert abrupt[abrupt.index("--name") + 1] == "chain2wire-live-ci-rebalance-probe"
    assert "demo-worker" in demo
    assert "live-worker" in live
    assert "--no-deps" in demo and "--no-deps" in live
    assert "kafka_client_security_options" in probe
    assert "enable_auto_commit=False" in probe
    assert "consumer.commit(" not in probe
    assert "consumer.close(autocommit=False)" in probe
    assert "CHAIN2WIRE_GROUP_ASSIGNED=" in probe
    assert "CHAIN2WIRE_GROUP_CONSUMED=" in probe
    assert "CHAIN2WIRE_GROUP_WAITING_FOR_KILL=1" in probe


def test_consumer_group_rebalance_helper_joins_and_leaves_without_committing(monkeypatch):
    assignment = {
        "topic": "chain2wire.live.events.v1",
        "group_id": "chain2wire-live-worker-v1",
        "assigned_partitions": [1],
        "topic_partition_count": 3,
    }
    consumed = {
        "event_id": "event-2",
        "commits_attempted": 0,
        "commits_enabled": False,
    }

    class CapturedInput(io.StringIO):
        def __init__(self):
            super().__init__()
            self.captured = ""

        def close(self):
            self.captured = self.getvalue()
            super().close()

    class FakeProcess:
        def __init__(self):
            self.stdin = CapturedInput()
            self.stdout = io.StringIO(
                "CHAIN2WIRE_GROUP_ASSIGNED=" + json.dumps(assignment) + "\n"
            )
            self.stderr = io.StringIO()
            self.returncode = None
            self.command = None
            self.terminate_calls = 0

        def poll(self):
            return self.returncode

        def communicate(self, timeout=None):
            self.returncode = 0 if self.returncode is None else self.returncode
            return "CHAIN2WIRE_GROUP_CONSUMED=" + json.dumps(consumed) + "\n", ""

        def terminate(self):
            self.terminate_calls += 1
            self.returncode = -15

        def kill(self):
            self.returncode = -9

    process = FakeProcess()
    commands = []

    def fake_popen(command, **kwargs):
        commands.append((command, kwargs))
        process.command = command
        return process

    monkeypatch.setattr("eval.verify_compose_runtime.subprocess.Popen", fake_popen)
    monkeypatch.setattr(
        "eval.verify_compose_runtime.select.select",
        lambda readers, _writers, _errors, _timeout: (readers, [], []),
    )
    monkeypatch.setattr(
        "eval.verify_compose_runtime._compose_restart_count",
        lambda *_args: 4,
    )
    published = {"event_ids": ["event-1", "event-2", "event-3"]}

    result = _exercise_consumer_group_rebalance(
        "live",
        publish=lambda: published,
    )

    assert result["group_id"] == assignment["group_id"]
    assert result["assigned_partitions"] == [1]
    assert result["topic_partition_count"] == 3
    assert result["probe_consumed_event_id"] == "event-2"
    assert result["probe_commits_attempted"] == 0
    assert result["probe_commits_enabled"] is False
    assert result["worker_restart_count_before"] == 4
    assert process.stdin.captured == json.dumps(published["event_ids"]) + "\n"
    assert commands[0][0][-5:] == [
        "live", "chain2wire.live.events.v1", "chain2wire-live-worker-v1", "90", "graceful"
    ]
    assert commands[0][1]["stdin"] is subprocess.PIPE
    assert process.returncode == 0


def test_consumer_group_rebalance_helper_kills_uncommitted_member_ungracefully(monkeypatch):
    assignment = {
        "topic": "chain2wire.live.events.v1",
        "group_id": "chain2wire-live-worker-v1",
        "assigned_partitions": [0, 2],
        "topic_partition_count": 3,
    }
    consumed = {
        "event_id": "event-abrupt",
        "commits_attempted": 0,
        "commits_enabled": False,
    }

    class CapturedInput(io.StringIO):
        def __init__(self):
            super().__init__()
            self.captured = ""

        def close(self):
            self.captured = self.getvalue()
            super().close()

    class FakeProcess:
        def __init__(self):
            self.stdin = CapturedInput()
            self.stdout = io.StringIO(
                "CHAIN2WIRE_GROUP_ASSIGNED=" + json.dumps(assignment) + "\n"
                + "CHAIN2WIRE_GROUP_CONSUMED=" + json.dumps(consumed) + "\n"
            )
            self.stderr = io.StringIO()
            self.returncode = None
            self.terminate_calls = 0

        def poll(self):
            return self.returncode

        def communicate(self, timeout=None):
            return "", ""

        def terminate(self):
            self.terminate_calls += 1
            self.returncode = -15

        def kill(self):
            self.returncode = -9

    process = FakeProcess()
    commands = []
    killed_modes = []

    def fake_popen(command, **kwargs):
        commands.append((command, kwargs))
        return process

    def fake_kill(mode):
        killed_modes.append(mode)
        process.returncode = 137

    monkeypatch.setattr("eval.verify_compose_runtime.subprocess.Popen", fake_popen)
    monkeypatch.setattr(
        "eval.verify_compose_runtime.select.select",
        lambda readers, _writers, _errors, _timeout: (readers, [], []),
    )
    monkeypatch.setattr(
        "eval.verify_compose_runtime._compose_restart_count",
        lambda *_args: 7,
    )
    monkeypatch.setattr(
        "eval.verify_compose_runtime._kill_consumer_group_rebalance_probe",
        fake_kill,
    )

    published = {"event_ids": ["event-a", "event-abrupt", "event-c"]}
    result = _exercise_consumer_group_rebalance(
        "live",
        publish=lambda: published,
        member_loss="abrupt",
    )

    assert result["probe_member_loss_mode"] == "abrupt"
    assert result["probe_killed_ungracefully"] is True
    assert result["probe_left_consumer_group"] is False
    assert result["probe_consumed_event_id"] == "event-abrupt"
    assert result["probe_commits_attempted"] == 0
    assert result["worker_restart_count_before"] == 7
    assert killed_modes == ["live"]
    assert process.returncode == 137
    assert process.terminate_calls == 0
    assert commands[0][0][-1] == "abrupt"
    assert process.stdin.captured == json.dumps(published["event_ids"]) + "\n"


def test_worker_backlog_helper_pauses_two_bursts_then_unpauses_and_measures(monkeypatch):
    actions = []
    published = []
    clock = iter([10.0, 12.0, 12.0, 15.0])
    restart_counts = iter([4, 4])

    def action(mode, verb, service):
        actions.append((mode, verb, service))

    def publish():
        burst_number = len(published) + 1
        value = {
            "event_count": 5,
            "burst_number": burst_number,
            "event_ids": [f"event-{burst_number}-{index}" for index in range(5)],
        }
        published.append(value)
        return value

    def assert_held(bursts):
        assert bursts == published
        assert actions == [("live", "pause", "live-worker")]

    def wait_for_drain(bursts, timeout):
        assert bursts == published
        assert timeout == 30
        assert actions[-1] == ("live", "unpause", "live-worker")
        return {"persisted_event_count": 10, "persisted_once": True}

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr(
        "eval.verify_compose_runtime._compose_restart_count",
        lambda *_args: next(restart_counts),
    )
    monkeypatch.setattr("eval.verify_compose_runtime.time.monotonic", lambda: next(clock))

    result = _exercise_worker_backlog_drain(
        "live",
        publish_burst=publish,
        assert_held=assert_held,
        wait_for_drain=wait_for_drain,
        timeout=30,
    )

    assert actions == [
        ("live", "pause", "live-worker"),
        ("live", "unpause", "live-worker"),
    ]
    assert result["worker_paused_before_publish"] is True
    assert result["burst_count"] == 2
    assert result["accepted_event_count"] == 10
    assert result["held_while_worker_paused"] is True
    assert result["persisted_once"] is True
    assert result["paused_seconds"] == 2.0
    assert result["drain_seconds_after_unpause"] == 3.0
    assert result["observed_records_per_second"] == 3.33
    assert result["worker_restart_count_before"] == result["worker_restart_count_after"] == 4
    assert result["worker_container_restarted"] is False


def test_worker_backlog_helper_attempts_unpause_when_pause_command_reports_failure(monkeypatch):
    actions = []

    def action(mode, verb, service):
        actions.append((mode, verb, service))
        if verb == "pause":
            raise OSError("pause command failed after applying the state")

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: 1)

    with pytest.raises(OSError, match="after applying the state"):
        _exercise_worker_backlog_drain(
            "demo",
            publish_burst=lambda: {"event_count": 1, "event_ids": ["demo-event-1"]},
            assert_held=lambda _bursts: None,
            wait_for_drain=lambda *_args: {"persisted_event_count": 1, "persisted_once": True},
        )

    assert actions == [
        ("demo", "pause", "demo-worker"),
        ("demo", "unpause", "demo-worker"),
    ]


def test_worker_backlog_helper_attempts_unpause_when_held_assertion_fails(monkeypatch):
    actions = []

    def action(mode, verb, service):
        actions.append((mode, verb, service))

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: 2)

    burst_number = 0

    def publish_distinct_burst():
        nonlocal burst_number
        burst_number += 1
        return {
            "event_count": 2,
            "event_ids": [f"demo-burst-{burst_number}-event-{index}" for index in range(2)],
        }

    with pytest.raises(AssertionError, match="record was durable while paused"):
        _exercise_worker_backlog_drain(
            "demo",
            publish_burst=publish_distinct_burst,
            assert_held=lambda _bursts: (_ for _ in ()).throw(
                AssertionError("record was durable while paused")
            ),
            wait_for_drain=lambda *_args: {"persisted_event_count": 2, "persisted_once": True},
        )

    assert actions == [
        ("demo", "pause", "demo-worker"),
        ("demo", "unpause", "demo-worker"),
    ]



def test_redpanda_outage_helper_confirms_queue_and_restores_services(monkeypatch):
    actions = []
    callbacks = []
    restart_counts = iter([2, 3])

    def action(mode, verb, service):
        actions.append((mode, verb, service))

    def assert_unprocessed(published):
        callbacks.append(published)
        assert actions[-2:] == [
            ("live", "stop", "redpanda"),
            ("live", "unpause", "live-worker"),
        ]

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: next(restart_counts))
    monkeypatch.setattr("eval.verify_compose_runtime._wait_for_redpanda_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr("eval.verify_compose_runtime.time.sleep", lambda _seconds: None)

    published = {"raw_object": {"sha256": "a" * 64}}
    result = _exercise_redpanda_outage(
        "live",
        publish=lambda: published,
        assert_unprocessed=assert_unprocessed,
        unavailable_seconds=5,
    )

    assert callbacks == [published]
    assert actions == [
        ("live", "pause", "live-worker"),
        ("live", "stop", "redpanda"),
        ("live", "unpause", "live-worker"),
        ("live", "start", "redpanda"),
    ]
    assert result["broker_healthy_after_restart"] is True
    assert result["worker_restart_count_before"] == 2
    assert result["worker_restart_count_after"] == 3
    assert result["worker_container_restarted"] is True


def test_redpanda_outage_helper_restores_broker_and_worker_when_assertion_fails(monkeypatch):
    actions = []

    def action(mode, verb, service):
        actions.append((mode, verb, service))

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: 0)
    monkeypatch.setattr("eval.verify_compose_runtime._wait_for_redpanda_health", lambda *_args, **_kwargs: True)
    monkeypatch.setattr("eval.verify_compose_runtime.time.sleep", lambda _seconds: None)

    with pytest.raises(AssertionError, match="no record"):
        _exercise_redpanda_outage(
            "demo",
            publish=lambda: {"run_id": "demo-1"},
            assert_unprocessed=lambda _published: (_ for _ in ()).throw(AssertionError("no record")),
        )

    assert ("demo", "start", "redpanda") in actions
    # The helper unpauses before checking the event, so the worker is already live.
    assert actions.count(("demo", "unpause", "demo-worker")) == 1


def test_redpanda_outage_helper_attempts_unpause_if_pause_command_fails(monkeypatch):
    actions = []

    def action(mode, verb, service):
        actions.append((mode, verb, service))
        if verb == "pause":
            raise OSError("Docker pause response failed after the side effect")

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: 0)

    with pytest.raises(OSError, match="after the side effect"):
        _exercise_redpanda_outage(
            "demo",
            publish=lambda: {"run_id": "demo-1"},
            assert_unprocessed=lambda _published: None,
        )

    assert actions == [
        ("demo", "pause", "demo-worker"),
        ("demo", "unpause", "demo-worker"),
    ]


def test_redpanda_outage_helper_restarts_broker_if_stop_command_fails_after_side_effect(monkeypatch):
    actions = []

    def action(mode, verb, service):
        actions.append((mode, verb, service))
        if verb == "stop":
            raise OSError("Docker stop response failed after stopping broker")

    monkeypatch.setattr("eval.verify_compose_runtime._compose_service_action", action)
    monkeypatch.setattr("eval.verify_compose_runtime._compose_restart_count", lambda *_args: 0)
    monkeypatch.setattr("eval.verify_compose_runtime._wait_for_redpanda_health", lambda *_args, **_kwargs: True)

    with pytest.raises(OSError, match="after stopping broker"):
        _exercise_redpanda_outage(
            "live",
            publish=lambda: {"raw_object": {"sha256": "a" * 64}},
            assert_unprocessed=lambda _published: None,
        )

    assert actions == [
        ("live", "pause", "live-worker"),
        ("live", "stop", "redpanda"),
        ("live", "start", "redpanda"),
        ("live", "unpause", "live-worker"),
    ]


def test_compose_prefix_keeps_demo_and_live_project_names_and_env_files_separate():
    demo = _compose_prefix("demo")
    live = _compose_prefix("live")

    assert "chain2wire-demo-ci" in demo
    assert ".env.demo" in demo
    assert "compose.demo.yaml" in demo
    assert "chain2wire-live-ci" in live
    assert ".env.live" in live
    assert "compose.live.yaml" in live



def test_worker_failure_wait_can_require_endpoint_connection_error(monkeypatch):
    class Completed:
        returncode = 0
        stdout = (
            "LIVE processing failed; retaining broker offset\\n"
            "botocore.exceptions.EndpointConnectionError: connection refused\\n"
        )
        stderr = ""

    monkeypatch.setattr(
        "eval.verify_compose_runtime.subprocess.run",
        lambda *_args, **_kwargs: Completed(),
    )
    monkeypatch.setattr("eval.verify_compose_runtime.time.sleep", lambda _seconds: None)

    assert _wait_for_worker_failure(
        "live",
        since="2026-12-14T00:00:00+00:00",
        marker="LIVE processing failed; retaining broker offset",
        cause_marker="EndpointConnectionError",
        timeout=1,
    ) is True


def test_worker_failure_wait_rejects_a_different_exception_when_cause_is_required(monkeypatch):
    class Completed:
        returncode = 0
        stdout = (
            "LIVE processing failed; retaining broker offset\\n"
            "psycopg.OperationalError: database unavailable\\n"
        )
        stderr = ""

    clock = iter([10.0, 10.1, 12.0])
    monkeypatch.setattr(
        "eval.verify_compose_runtime.subprocess.run",
        lambda *_args, **_kwargs: Completed(),
    )
    monkeypatch.setattr("eval.verify_compose_runtime.time.sleep", lambda _seconds: None)
    monkeypatch.setattr("eval.verify_compose_runtime.time.monotonic", lambda: next(clock))

    assert _wait_for_worker_failure(
        "live",
        since="2026-12-14T00:00:00+00:00",
        marker="LIVE processing failed; retaining broker offset",
        cause_marker="EndpointConnectionError",
        timeout=1,
    ) is False
