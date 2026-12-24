"""Exercise the isolated DEMO and LIVE Compose profiles over HTTP.

This is a disposable integration smoke test. It creates only synthetic fixtures,
uses short-lived CI JWTs, and never calls a public service or an active SOAR adapter.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import select
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def read_dotenv(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value
    return values


def make_ci_jwt(
    role: str,
    settings: dict[str, str],
    *,
    token_id: str | None = None,
) -> str:
    keys = json.loads(settings["SOC_JWT_SIGNING_KEYS"])
    kid, secret = next(iter(keys.items()))
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT", "kid": kid}
    claims = {
        "sub": "chain2wire-compose-ci",
        "jti": token_id or f"compose-ci-{role.lower()}-{time.time_ns()}",
        "iss": settings["SOC_JWT_ISSUER"],
        "aud": settings["SOC_JWT_AUDIENCE"],
        "tenant_id": "LIVE",
        "role": role,
        "iat": now,
        "nbf": now - 5,
        "exp": now + 1800,
    }
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":"), sort_keys=True).encode())
        + "."
        + _b64url(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode())
    )
    signature = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return signing_input + "." + _b64url(signature)


def request(
    url: str,
    *,
    method: str = "GET",
    token: str | None = None,
    payload: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, Any]:
    request_headers = {"Accept": "application/json"}
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    if token:
        request_headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=payload, method=method, headers=request_headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status, raw = response.status, response.read(4 * 1024 * 1024)
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read(4 * 1024 * 1024)
    try:
        decoded = raw.decode("utf-8")
        if decoded:
            try:
                return status, json.loads(decoded)
            except json.JSONDecodeError:
                return status, decoded
        return status, None
    except UnicodeDecodeError:
        return status, raw


def expect(url: str, *, token: str | None = None, status: int = 200) -> Any:
    actual, body = request(url, token=token)
    if actual != status:
        raise RuntimeError(f"{url.rsplit('/', 1)[-1]} returned HTTP {actual}, expected {status}: {body}")
    return body



def _validate_incident_evidence_links(
    evidence: Any,
    *,
    required_event_ids: set[str] | None = None,
) -> set[str]:
    """Require every incident evidence row to resolve to a content-addressed raw object."""
    if not isinstance(evidence, list) or not evidence:
        raise RuntimeError("incident detail omitted its evidence-link list")
    event_ids: set[str] = set()
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            raise RuntimeError(f"incident evidence row {index} is not an object")
        event_id = item.get("event_id")
        evidence_role = item.get("evidence_role")
        event_type = item.get("event_type")
        raw_bucket = item.get("raw_bucket")
        raw_key = item.get("raw_object_key")
        raw_sha256 = item.get("raw_sha256")
        if not all(isinstance(value, str) and value.strip() for value in (
            event_id, evidence_role, event_type, raw_bucket, raw_key, raw_sha256
        )):
            raise RuntimeError(f"incident evidence row {index} has an incomplete event/object reference")
        if len(raw_sha256) != 64 or any(character not in "0123456789abcdef" for character in raw_sha256):
            raise RuntimeError(f"incident evidence row {index} has an invalid SHA-256 reference")
        if "/sha256/" not in raw_key or not raw_key.endswith(raw_sha256):
            raise RuntimeError(f"incident evidence row {index} object key does not bind to its SHA-256")
        if event_id in event_ids:
            raise RuntimeError(f"incident evidence contains duplicate event_id {event_id!r}")
        event_ids.add(event_id)
    missing = set(required_event_ids or set()) - event_ids
    if missing:
        raise RuntimeError(f"incident evidence links omitted required context event IDs: {sorted(missing)!r}")
    return event_ids


def _compose_prefix(mode: str) -> list[str]:
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    return [
        "docker", "compose",
        "--project-name", f"chain2wire-{selected}-ci",
        "--env-file", f".env.{selected}",
        "-f", "docker-compose.yml",
        "-f", f"compose.{selected}.yaml",
        "--profile", selected,
    ]


def _consumer_group_rebalance_probe_script() -> str:
    """Return a second-member probe that never commits offsets."""
    return r'''
import json
import os
import sys
import time

from kafka import KafkaConsumer
from shared.kafka_security import kafka_client_security_options

mode, topic, group_id, timeout_text, member_loss = sys.argv[1:6]
timeout = float(timeout_text)
if member_loss not in {"graceful", "abrupt"}:
    raise ValueError("member_loss must be graceful or abrupt")
bootstrap = (
    os.environ["LIVE_KAFKA_BOOTSTRAP_SERVERS"]
    if mode == "live"
    else os.environ["DEMO_KAFKA_BOOTSTRAP_SERVERS"]
)
consumer = KafkaConsumer(
    topic,
    bootstrap_servers=bootstrap.split(","),
    **kafka_client_security_options(bootstrap),
    group_id=group_id,
    enable_auto_commit=False,
    auto_offset_reset="earliest",
    max_poll_records=1,
    max_poll_interval_ms=120000,
    session_timeout_ms=10000,
    heartbeat_interval_ms=3000,
    consumer_timeout_ms=0,
    client_id="chain2wire-compose-rebalance-probe",
)
buffered = []
try:
    deadline = time.monotonic() + timeout
    assigned = set()
    partitions = set()
    while time.monotonic() < deadline:
        returned = consumer.poll(timeout_ms=1000, max_records=1)
        for messages in returned.values():
            buffered.extend(messages)
        assigned = consumer.assignment()
        if assigned:
            partitions = consumer.partitions_for_topic(topic) or set()
            if not partitions:
                raise RuntimeError("Kafka probe could not discover topic partitions")
            if len(assigned) >= len(partitions):
                raise RuntimeError(
                    "Kafka probe received every topic partition; original worker was not a second group member"
                )
            print(
                "CHAIN2WIRE_GROUP_ASSIGNED="
                + json.dumps(
                    {
                        "topic": topic,
                        "group_id": group_id,
                        "assigned_partitions": sorted(item.partition for item in assigned),
                        "topic_partition_count": len(partitions),
                    },
                    sort_keys=True,
                ),
                flush=True,
            )
            break
    if not assigned:
        raise RuntimeError("Kafka probe did not receive a consumer-group partition assignment")

    expected_line = sys.stdin.readline()
    if not expected_line:
        raise RuntimeError("Kafka probe did not receive the expected event IDs")
    expected_ids = json.loads(expected_line)
    if not isinstance(expected_ids, list) or not expected_ids:
        raise RuntimeError("Kafka probe expected event ID list is invalid")
    expected = {str(item) for item in expected_ids}

    consumed_id = None
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and consumed_id is None:
        current = list(buffered)
        buffered.clear()
        returned = consumer.poll(timeout_ms=1000, max_records=8)
        for messages in returned.values():
            current.extend(messages)
        for message in current:
            if not isinstance(message.value, (bytes, bytearray)):
                continue
            try:
                envelope = json.loads(bytes(message.value).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            event_id = envelope.get("event_id") if isinstance(envelope, dict) else None
            if isinstance(event_id, str) and event_id in expected:
                consumed_id = event_id
                break
    if consumed_id is None:
        raise RuntimeError("Kafka probe did not consume one of the queued rebalance test records")

    # No commit() call is made; closing with autocommit disabled leaves this
    # record available for redelivery when the original worker regains assignment.
    print(
        "CHAIN2WIRE_GROUP_CONSUMED="
        + json.dumps(
            {
                "event_id": consumed_id,
                "commits_attempted": 0,
                "commits_enabled": False,
            },
            sort_keys=True,
        ),
        flush=True,
    )
    if member_loss == "abrupt":
        # Hold the uncommitted record until the parent sends SIGKILL to this
        # container. The finally block must not run in the abrupt-loss case.
        print("CHAIN2WIRE_GROUP_WAITING_FOR_KILL=1", flush=True)
        while True:
            time.sleep(1)
finally:
    consumer.close(autocommit=False)
'''


def _consumer_group_rebalance_probe_command(
    mode: str, *, member_loss: str = "graceful"
) -> list[str]:
    """Run a temporary consumer in the same worker service/network/credentials."""
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    if member_loss not in {"graceful", "abrupt"}:
        raise ValueError("member_loss must be graceful or abrupt")
    worker = f"{selected}-worker"
    container_name = f"chain2wire-{selected}-ci-rebalance-probe"
    return [
        *_compose_prefix(selected),
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "--name",
        container_name,
        "--entrypoint",
        "python",
        worker,
        "-c",
        _consumer_group_rebalance_probe_script(),
        selected,
        "chain2wire.live.events.v1" if selected == "live" else "chain2wire.demo.events.v1",
        "chain2wire-live-worker-v1" if selected == "live" else "chain2wire-demo-worker-v1",
        "90",
        member_loss,
    ]


def _kill_consumer_group_rebalance_probe(mode: str) -> None:
    """SIGKILL only the known, mode-scoped disposable rebalance probe."""
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    container_name = f"chain2wire-{selected}-ci-rebalance-probe"
    result = subprocess.run(
        ["docker", "kill", "--signal", "KILL", container_name],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{selected.upper()} rebalance probe container could not be killed ungracefully")


def _exercise_consumer_group_rebalance(
    mode: str,
    *,
    publish: Any,
    timeout: int = 120,
    member_loss: str = "graceful",
) -> dict[str, Any]:
    """Join a second group member, consume uncommitted, then leave or be killed.

    The original worker must reclaim the partition and drain the synthetic batch.
    """
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    if member_loss not in {"graceful", "abrupt"}:
        raise ValueError("member_loss must be graceful or abrupt")
    worker = f"{selected}-worker"
    restart_count_before = _compose_restart_count(selected, worker)
    process = subprocess.Popen(
        _consumer_group_rebalance_probe_command(selected, member_loss=member_loss),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    try:
        assert process.stdout is not None
        ready_fd, _write_fd, _error_fd = select.select([process.stdout], [], [], timeout)
        if not ready_fd:
            raise RuntimeError(f"{selected.upper()} second Kafka group member did not receive an assignment")
        ready_line = process.stdout.readline().strip()
        marker = "CHAIN2WIRE_GROUP_ASSIGNED="
        if not ready_line.startswith(marker):
            raise RuntimeError(f"{selected.upper()} Kafka probe failed before assignment (exit={process.poll()})")
        assignment = json.loads(ready_line[len(marker):])
        if (
            assignment.get("group_id")
            != ("chain2wire-live-worker-v1" if selected == "live" else "chain2wire-demo-worker-v1")
            or not assignment.get("assigned_partitions")
            or assignment.get("topic_partition_count", 0) <= len(assignment.get("assigned_partitions", []))
        ):
            raise RuntimeError(f"{selected.upper()} Kafka probe did not join alongside the original worker")

        published = publish()
        event_ids = published.get("event_ids") if isinstance(published, dict) else None
        if (
            not isinstance(event_ids, list)
            or not event_ids
            or any(not isinstance(item, str) or not item for item in event_ids)
            or len(set(event_ids)) != len(event_ids)
        ):
            raise RuntimeError(f"{selected.upper()} rebalance publisher returned invalid or duplicate event IDs")
        assert process.stdin is not None
        process.stdin.write(json.dumps(event_ids) + "\n")
        process.stdin.flush()

        if member_loss == "abrupt":
            consumed_fd, _write_fd, _error_fd = select.select([process.stdout], [], [], timeout)
            if not consumed_fd:
                raise RuntimeError(f"{selected.upper()} Kafka probe did not consume a record before member kill")
            consumed_line = process.stdout.readline().strip()
            if not consumed_line.startswith("CHAIN2WIRE_GROUP_CONSUMED="):
                raise RuntimeError(f"{selected.upper()} Kafka probe failed before its uncommitted-consume report")
            consumed_lines = [consumed_line]
            _kill_consumer_group_rebalance_probe(selected)
            stdout_rest, stderr = process.communicate(timeout=timeout)
            if process.returncode == 0:
                raise RuntimeError(f"{selected.upper()} abrupt member-loss probe exited successfully instead of being killed")
        else:
            stdout_rest, stderr = process.communicate(timeout=timeout)
            if process.returncode != 0:
                raise RuntimeError(
                    f"{selected.upper()} second Kafka group member failed (exit={process.returncode})"
                )
            lines = stdout_rest.splitlines()
            consumed_lines = [item for item in lines if item.startswith("CHAIN2WIRE_GROUP_CONSUMED=")]
            if len(consumed_lines) != 1:
                raise RuntimeError(f"{selected.upper()} Kafka probe omitted its uncommitted-consume report")
        consumed = json.loads(consumed_lines[0].split("=", 1)[1])
        if (
            consumed.get("commits_enabled") is not False
            or consumed.get("commits_attempted") != 0
            or consumed.get("event_id") not in event_ids
        ):
            raise RuntimeError(f"{selected.upper()} Kafka probe committed or consumed an unrelated record")
        return {
            "mode": selected.upper(),
            "topic": assignment["topic"],
            "group_id": assignment["group_id"],
            "assigned_partitions": assignment["assigned_partitions"],
            "topic_partition_count": assignment["topic_partition_count"],
            "expected_event_count": len(event_ids),
            "probe_consumed_event_id": consumed["event_id"],
            "probe_commits_attempted": 0,
            "probe_commits_enabled": False,
            "probe_left_consumer_group": member_loss == "graceful",
            "probe_member_loss_mode": member_loss,
            "probe_killed_ungracefully": member_loss == "abrupt",
            "worker_restart_count_before": restart_count_before,
            "published": published,
        }
    finally:
        if process.poll() is None:
            if member_loss == "abrupt":
                try:
                    _kill_consumer_group_rebalance_probe(selected)
                except Exception:
                    process.terminate()
            else:
                process.terminate()
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate(timeout=10)
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream is not None and not stream.closed:
                stream.close()


def _compose_service_action(mode: str, action: str, service: str) -> None:
    """Run a narrowly scoped service action in the selected disposable stack."""
    selected = mode.strip().lower()
    if action not in {"pause", "unpause", "stop", "start"}:
        raise ValueError("unsupported Compose fault-injection action")
    if service not in {f"{selected}-worker", f"{selected}-postgres", f"{selected}-minio", "redpanda"}:
        raise ValueError("fault injection is restricted to the selected mode's worker/database/object store/broker")
    command = [*_compose_prefix(selected), action, service]
    result = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=90
    )
    if result.returncode != 0:
        # Never echo Compose output here: it may contain environment-expanded
        # connection details from an operator's disposable test environment.
        raise RuntimeError(
            f"{selected.upper()} fault-injection action {action} failed for {service} "
            f"(exit={result.returncode})"
        )





def _exercise_worker_backlog_drain(
    mode: str,
    *,
    publish_burst: Any,
    assert_held: Any,
    wait_for_drain: Any,
    timeout: int = 180,
) -> dict[str, Any]:
    """Pause one worker, queue two bursts, then measure exact-once drain time.

    The API/broker acceptance is distinguished from durable worker persistence.
    This is a bounded single-node CI observation, not a Kafka lag metric or SLO.
    """
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    if timeout < 1:
        raise ValueError("backlog drain timeout must be positive")
    worker = f"{selected}-worker"
    restart_count_before = _compose_restart_count(selected, worker)
    pause_started = time.monotonic()
    pause_attempted = False
    bursts: list[dict[str, Any]] = []
    expected_count = 0
    try:
        # Attempt unpause even when the Docker pause command reports an error:
        # a CLI error can arrive after the daemon applied the state change.
        pause_attempted = True
        _compose_service_action(selected, "pause", worker)
        bursts = [publish_burst(), publish_burst()]
        if len(bursts) != 2 or any(not isinstance(item, dict) for item in bursts):
            raise RuntimeError(f"{selected.upper()} backlog publisher did not return two burst reports")
        counts = [item.get("event_count") for item in bursts]
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in counts):
            raise RuntimeError(f"{selected.upper()} backlog burst omitted a positive event_count")
        all_event_ids: list[str] = []
        for burst, event_count in zip(bursts, counts, strict=True):
            event_ids = burst.get("event_ids")
            if (
                not isinstance(event_ids, list)
                or len(event_ids) != event_count
                or any(not isinstance(event_id, str) or not event_id for event_id in event_ids)
            ):
                raise RuntimeError(f"{selected.upper()} backlog burst event IDs do not match its accepted count")
            all_event_ids.extend(event_ids)
        if len(set(all_event_ids)) != len(all_event_ids):
            raise RuntimeError(f"{selected.upper()} backlog bursts contain duplicate event IDs")
        expected_count = sum(counts)
        assert_held(bursts)
    finally:
        if pause_attempted:
            _compose_service_action(selected, "unpause", worker)

    paused_seconds = max(0.0, time.monotonic() - pause_started)
    drain_started = time.monotonic()
    drain_report = wait_for_drain(bursts, timeout)
    drain_seconds = max(0.0, time.monotonic() - drain_started)
    if not isinstance(drain_report, dict):
        raise RuntimeError(f"{selected.upper()} backlog drain verifier returned no report")
    persisted_count = drain_report.get("persisted_event_count")
    if persisted_count != expected_count:
        raise RuntimeError(
            f"{selected.upper()} backlog drain persisted {persisted_count!r} records; expected {expected_count}"
        )
    if drain_report.get("persisted_once") is not True:
        raise RuntimeError(f"{selected.upper()} backlog drain did not prove exact-once persistence")

    restart_count_after = _compose_restart_count(selected, worker)
    if restart_count_after != restart_count_before:
        raise RuntimeError(f"{selected.upper()} worker container restarted during the backlog drain test")
    safe_drain_seconds = max(drain_seconds, 0.001)
    return {
        "worker_paused_before_publish": True,
        "burst_count": 2,
        "accepted_event_count": expected_count,
        "held_while_worker_paused": True,
        "persisted_event_count": persisted_count,
        "persisted_once": True,
        "paused_seconds": round(paused_seconds, 3),
        "drain_seconds_after_unpause": round(drain_seconds, 3),
        "observed_records_per_second": round(expected_count / safe_drain_seconds, 2),
        "worker_restart_count_before": restart_count_before,
        "worker_restart_count_after": restart_count_after,
        "worker_container_restarted": False,
    }

def _wait_for_worker_failure(
    mode: str,
    *,
    since: str,
    marker: str,
    cause_marker: str | None = None,
    timeout: int = 45,
) -> bool:
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    worker = f"{selected}-worker"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = subprocess.run(
            [
                *_compose_prefix(selected),
                "logs", "--no-color", "--since", since, "--tail", "200", worker,
            ],
            check=False, capture_output=True, text=True, timeout=10,
        )
        output = result.stdout or ""
        if (
            result.returncode == 0
            and marker in output
            and (cause_marker is None or cause_marker in output)
        ):
            return True
        time.sleep(1)
    return False


def _exercise_worker_dependency_outage(
    mode: str,
    *,
    dependency: str,
    publish: Any,
    failure_marker: str,
    cause_marker: str | None = None,
    timeout: int = 45,
) -> dict[str, Any]:
    """Stop one isolated dependency while the selected worker handles a record.

    The worker must retain the original offset after a transient failure, then
    replay after the dependency returns. Only the selected mode's worker,
    PostgreSQL or MinIO service is controllable by this disposable-stack helper.
    """
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    if dependency not in {"postgres", "minio"}:
        raise ValueError("dependency must be postgres or minio")
    worker = f"{selected}-worker"
    service = f"{selected}-{dependency}"
    worker_paused = False
    dependency_stopped = False

    _compose_service_action(selected, "pause", worker)
    worker_paused = True
    try:
        published = publish()
        _compose_service_action(selected, "stop", service)
        dependency_stopped = True
        failure_since = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _compose_service_action(selected, "unpause", worker)
        worker_paused = False

        if not _wait_for_worker_failure(
            selected,
            since=failure_since,
            marker=failure_marker,
            cause_marker=cause_marker,
            timeout=timeout,
        ):
            raise RuntimeError(
                f"{selected.upper()} worker did not report offset retention during the {dependency} outage"
            )

        _compose_service_action(selected, "start", service)
        dependency_stopped = False
        return {
            "mode": selected.upper(),
            "dependency": dependency,
            "dependency_stopped_during_worker_processing": True,
            "worker_offset_retention_observed": True,
            "dependency_restart_requested": True,
            "failure_cause_marker_observed": cause_marker,
            "published": published,
        }
    finally:
        # Restore the disposable service/worker even if log inspection or publish fails.
        if dependency_stopped:
            _compose_service_action(selected, "start", service)
        if worker_paused:
            _compose_service_action(selected, "unpause", worker)


def _compose_restart_count(mode: str, service: str) -> int:
    """Return the restart count for one service in the selected disposable stack."""
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    allowed = {f"{selected}-worker", "redpanda"}
    if service not in allowed:
        raise ValueError("restart-count inspection is restricted to the selected worker or broker")
    listed = subprocess.run(
        [*_compose_prefix(selected), "ps", "-q", service],
        check=False, capture_output=True, text=True, timeout=15,
    )
    container_id = (listed.stdout or "").strip()
    if listed.returncode != 0 or not container_id:
        raise RuntimeError(f"could not resolve the {selected.upper()} {service} container")
    inspected = subprocess.run(
        ["docker", "inspect", "--format", "{{.RestartCount}}", container_id],
        check=False, capture_output=True, text=True, timeout=15,
    )
    if inspected.returncode != 0:
        raise RuntimeError(f"could not inspect the {selected.upper()} {service} restart count")
    try:
        return int(inspected.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"invalid restart count for {selected.upper()} {service}") from exc


def _wait_for_redpanda_health(mode: str, *, timeout: int = 90) -> bool:
    """Wait until the selected Compose project's Redpanda healthcheck passes."""
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        listed = subprocess.run(
            [*_compose_prefix(selected), "ps", "-q", "redpanda"],
            check=False, capture_output=True, text=True, timeout=15,
        )
        container_id = (listed.stdout or "").strip()
        if listed.returncode == 0 and container_id:
            inspected = subprocess.run(
                ["docker", "inspect", "--format", "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}", container_id],
                check=False, capture_output=True, text=True, timeout=15,
            )
            if inspected.returncode == 0 and inspected.stdout.strip() == "healthy":
                return True
        time.sleep(2)
    return False


def _exercise_redpanda_outage(
    mode: str,
    *,
    publish: Any,
    assert_unprocessed: Any,
    unavailable_seconds: int = 5,
    timeout: int = 90,
) -> dict[str, Any]:
    """Stop only the selected Compose project's broker while one record is queued.

    The selected worker is paused while the API publishes and acknowledges the
    record, then Redpanda is stopped. The worker is resumed while the broker is
    unavailable, and the caller confirms that the record is not yet durable in
    the SOC event store. After Redpanda is healthy again, the caller verifies
    that the queued record is processed exactly once.
    """
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    worker = f"{selected}-worker"
    worker_pause_attempted = False
    broker_stop_attempted = False
    restart_count_before = _compose_restart_count(selected, worker)

    try:
        # Mark the action before calling Docker: a client timeout/non-zero result
        # can arrive after the daemon has already applied the state change.
        worker_pause_attempted = True
        _compose_service_action(selected, "pause", worker)
        published = publish()
        broker_stop_attempted = True
        _compose_service_action(selected, "stop", "redpanda")
        _compose_service_action(selected, "unpause", worker)
        worker_pause_attempted = False

        time.sleep(unavailable_seconds)
        assert_unprocessed(published)

        _compose_service_action(selected, "start", "redpanda")
        if not _wait_for_redpanda_health(selected, timeout=timeout):
            raise RuntimeError(f"{selected.upper()} Redpanda did not become healthy after restart")
        broker_stop_attempted = False

        restart_count_after = _compose_restart_count(selected, worker)
        return {
            "mode": selected.upper(),
            "broker": "redpanda",
            "broker_stopped_while_record_queued": True,
            "worker_resumed_during_broker_outage": True,
            "record_remained_unprocessed_while_broker_unavailable": True,
            "broker_healthy_after_restart": True,
            "worker_restart_count_before": restart_count_before,
            "worker_restart_count_after": restart_count_after,
            "worker_container_restarted": restart_count_after > restart_count_before,
            "published": published,
        }
    finally:
        # Always make a compensating request if a state-changing Docker action
        # was attempted, even when the Docker client itself reports failure.
        # The nested finally guarantees an attempted worker unpause even when
        # Redpanda itself cannot be restored.
        try:
            if broker_stop_attempted:
                _compose_service_action(selected, "start", "redpanda")
                if not _wait_for_redpanda_health(selected, timeout=timeout):
                    raise RuntimeError(
                        f"{selected.upper()} Redpanda could not be restored during fault-injection cleanup"
                    )
        finally:
            if worker_pause_attempted:
                _compose_service_action(selected, "unpause", worker)


def _restart_live_services(services: tuple[str, ...]) -> None:
    compose = _compose_prefix("live")
    for service in services:
        result = subprocess.run(
            [*compose, "restart", service],
            check=False,
            capture_output=True,
            text=True,
            timeout=150,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout)[-1500:]
            raise RuntimeError(
                f"LIVE service restart failed for {service}: {detail}"
            )


def _verify_live_raw_object_after_restart(
    *, bucket: str, key: str, sha256: str, size_bytes: int
) -> None:
    verifier = (
        "from services.live.settings import LiveSettings; "
        "from services.live.object_store import S3ObjectStore; "
        "import sys; "
        "s=LiveSettings.from_env(); "
        "ok=S3ObjectStore(s).verify("
        "sys.argv[1], sys.argv[2], sys.argv[3], "
        "expected_size=int(sys.argv[4]), max_bytes=s.max_event_bytes); "
        "print('OBJECT_OK' if ok else 'OBJECT_FAILED')"
    )
    command = [
        "docker", "compose",
        "--project-name", "chain2wire-live-ci",
        "--env-file", ".env.live",
        "-f", "docker-compose.yml",
        "-f", "compose.live.yaml",
        "--profile", "live",
        "exec", "-T", "live-api",
        "python", "-c", verifier, bucket, key, sha256, str(size_bytes),
    ]
    result = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=45
    )
    if result.returncode != 0 or "OBJECT_OK" not in result.stdout:
        detail = (result.stderr or result.stdout)[-1500:]
        raise RuntimeError(
            f"LIVE raw object could not be re-verified after restart: {detail}"
        )


def _wait_for_live_recovery(base: str, *, timeout: int = 180) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    latest: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            latest = candidate if isinstance(candidate, dict) else None
            if (
                isinstance(candidate, dict)
                and candidate.get("status") == "ok"
                and candidate.get("mode") == "LIVE"
                and candidate.get("tenant_id") == "LIVE"
                and candidate.get("database_ready") is True
                and candidate.get("worker_ready") is True
            ):
                return candidate
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(3)
    raise RuntimeError(
        "LIVE services did not recover after dependency restart; "
        f"last_health={latest!r}"
    )


def _exercise_live_jwt_revocation(
    base: str,
    settings: dict[str, str],
) -> tuple[dict[str, Any], str, str]:
    """Exercise persistent LIVE JWT revocation through HTTP and the real PG role."""
    admin_token = make_ci_jwt("Admin", settings)
    analyst_token = make_ci_jwt("Analyst", settings)
    target_jti = f"compose-ci-revocation-target-{time.time_ns()}"
    target_token = make_ci_jwt("Read-Only", settings, token_id=target_jti)
    payload = json.dumps(
        {"jti": target_jti, "reason": "disposable Compose revocation acceptance"}
    ).encode("utf-8")

    initial_status, initial_body = request(base + "/v1/overview", token=target_token)
    if initial_status != 200 or not isinstance(initial_body, dict):
        raise RuntimeError("LIVE revocation target JWT was not valid before revocation")

    analyst_status, _analyst_body = request(
        base + "/v1/auth/revocations",
        method="POST",
        token=analyst_token,
        payload=payload,
    )
    if analyst_status != 403:
        raise RuntimeError(
            f"LIVE authenticated non-Admin revocation attempt returned HTTP {analyst_status}; expected 403"
        )

    revoke_status, revoked = request(
        base + "/v1/auth/revocations",
        method="POST",
        token=admin_token,
        payload=payload,
    )
    if (
        revoke_status != 201
        or not isinstance(revoked, dict)
        or revoked.get("mode") != "LIVE"
        or revoked.get("tenant_id") != "LIVE"
        or revoked.get("revoked") is not True
        or revoked.get("newly_revoked") is not True
    ):
        raise RuntimeError(f"LIVE Admin revocation failed with HTTP {revoke_status}")

    fingerprint = hashlib.sha256(
        ("chain2wire:LIVE:jwt:jti:" + target_jti).encode("utf-8")
    ).hexdigest()
    if revoked.get("jti_sha256") != fingerprint or target_jti in json.dumps(revoked):
        raise RuntimeError("LIVE revocation response did not return only the expected jti fingerprint")

    expiry_text = revoked.get("expires_at")
    if not isinstance(expiry_text, str):
        raise RuntimeError("LIVE revocation response omitted the persisted expiry")
    try:
        expires_at = datetime.fromisoformat(expiry_text)
    except ValueError as exc:
        raise RuntimeError("LIVE revocation returned an invalid expiry timestamp") from exc
    if expires_at.tzinfo is None:
        raise RuntimeError("LIVE revocation expiry must be timezone-aware")
    expiry_minutes = (expires_at - datetime.now(timezone.utc)).total_seconds() / 60
    if not 60 <= expiry_minutes <= 62:
        raise RuntimeError("LIVE revocation expiry is outside the expected 61-minute retention window")

    target_status, target_body = request(base + "/v1/overview", token=target_token)
    if (
        target_status != 401
        or not isinstance(target_body, dict)
        or target_body.get("detail") != "JWT has been revoked"
    ):
        raise RuntimeError("LIVE revoked JWT was not denied on a protected operator endpoint")

    admin_body = expect(base + "/v1/overview", token=admin_token)
    if admin_body.get("tenant_id") != "LIVE" or admin_body.get("mode") != "LIVE":
        raise RuntimeError("LIVE Admin lost access after revoking a different token")

    duplicate_status, duplicate = request(
        base + "/v1/auth/revocations",
        method="POST",
        token=admin_token,
        payload=payload,
    )
    if (
        duplicate_status != 201
        or not isinstance(duplicate, dict)
        or duplicate.get("newly_revoked") is not False
        or duplicate.get("expires_at") != expiry_text
    ):
        raise RuntimeError("LIVE duplicate revocation was not idempotent or changed the persisted expiry")

    # Inspect the actual database through the restricted LIVE API container
    # identity. The raw jti is used only as a negative-match probe; it must not
    # appear in the revocation row or corresponding audit records.
    database_probe = """import sys
from services.live.settings import LiveSettings
from services.live.postgres import PostgresLiveRepository

fingerprint, raw_jti, expected_expiry = sys.argv[1:4]
repository = PostgresLiveRepository(LiveSettings.from_env().database_url)
try:
    with repository.pool.connection() as connection:
        row = connection.execute(
            "SELECT jti_sha256, reason, expires_at FROM live_token_revocations "
            "WHERE tenant_id = 'LIVE' AND jti_sha256 = %s",
            (fingerprint,),
        ).fetchone()
        audit_rows = connection.execute(
            "SELECT action, payload_sha256, details FROM live_audit_log "
            "WHERE tenant_id = 'LIVE' AND payload_sha256 = %s ORDER BY audit_id",
            (fingerprint,),
        ).fetchall()
    if row is None:
        raise RuntimeError("revocation row missing")
    if row["expires_at"].isoformat() != expected_expiry:
        raise RuntimeError("database expiry differs from the API response")
    if [item["action"] for item in audit_rows] != [
        "auth.token.revoked", "auth.token.revoke_noop"
    ]:
        raise RuntimeError("revocation audit actions are missing or duplicated")
    if raw_jti in repr(row) or raw_jti in repr(audit_rows):
        raise RuntimeError("raw jti leaked into persistent storage or audit")
    chain = repository.verify_audit_chain()
    if chain.get("valid") is not True:
        raise RuntimeError("LIVE audit hash chain did not verify")
finally:
    repository.close()
print("LIVE_JWT_REVOCATION_DATABASE_OK")
"""
    command = [
        *_compose_prefix("live"),
        "exec", "-T", "live-api",
        "python", "-c", database_probe,
        fingerprint, target_jti, expiry_text,
    ]
    probe = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=45,
    )
    if probe.returncode != 0 or "LIVE_JWT_REVOCATION_DATABASE_OK" not in probe.stdout:
        raise RuntimeError(
            f"LIVE revocation database verification failed (exit={probe.returncode})"
        )

    return (
        {
            "passed": True,
            "admin_only": True,
            "raw_jti_absent_from_api_response": True,
            "database_revocation_row_confirmed": True,
            "raw_jti_absent_from_database_and_audit": True,
            "audit_chain_valid": True,
            "audit_actions": ["auth.token.revoked", "auth.token.revoke_noop"],
            "duplicate_revocation_idempotent": True,
            "expiry_minutes": round(expiry_minutes, 2),
            "revoked_token_rejected": True,
            "admin_still_authorized": True,
        },
        target_token,
        admin_token,
    )


def verify_demo(timeout: int = 150) -> dict[str, Any]:
    base = os.getenv("DEMO_CI_API_URL", "http://127.0.0.1:8002").rstrip("/")
    demo_env = read_dotenv(".env.demo")
    read_token = demo_env["DEMO_READ_TOKEN"]
    operator_token = demo_env["DEMO_OPERATOR_TOKEN"]

    deadline = time.monotonic() + 120
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            if candidate.get("status") == "ok" and candidate.get("interactive_demo") is True:
                health = candidate
                break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(3)
    if health is None:
        raise RuntimeError("DEMO API did not become healthy with interactive DEMO enabled")
    if health.get("backend") != "postgresql" or health.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO API is not using its isolated PostgreSQL tenant")

    catalogue = expect(base + "/api/v1/demo/scenarios", token=read_token)
    scenarios = catalogue.get("scenarios") if isinstance(catalogue, dict) else None
    if catalogue.get("mode") != "demo" or catalogue.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO scenario catalogue did not report its tenant/mode")
    if not isinstance(scenarios, list) or len(scenarios) != 4:
        raise RuntimeError("DEMO catalogue did not return all four inert scenarios")
    policy = catalogue.get("simulation_policy", {})
    if policy.get("payload_execution") is not False or policy.get("external_network_activity") is not False:
        raise RuntimeError("DEMO simulator policy allows an execution or external-network side effect")

    scenario = next((item for item in scenarios if item.get("key") == "unsigned-container-deployment"), None)
    if scenario is None:
        raise RuntimeError("expected deterministic unsigned-container-deployment fixture is missing")
    payload = json.dumps({}).encode("utf-8")
    status, started = request(
        base + "/api/v1/demo/scenarios/unsigned-container-deployment/run",
        method="POST",
        token=operator_token,
        payload=payload,
    )
    if status != 202 or not isinstance(started, dict):
        raise RuntimeError(f"DEMO scenario trigger returned HTTP {status}: {started}")
    if started.get("mode") != "demo" or started.get("tenant_id") != "DEMO":
        raise RuntimeError("DEMO scenario trigger returned the wrong tenant/mode")
    run_id = started.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        raise RuntimeError("DEMO scenario trigger did not return a run_id")

    deadline = time.monotonic() + timeout
    run: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        body = expect(base + "/api/v1/demo/runs/" + run_id, token=read_token)
        run = body.get("run") if isinstance(body, dict) else None
        if isinstance(run, dict) and run.get("status") in {"COMPLETED", "FAILED"}:
            break
        time.sleep(2)
    if not isinstance(run, dict) or run.get("status") != "COMPLETED":
        last_status = run.get("status") if isinstance(run, dict) else "missing"
        raise RuntimeError(f"DEMO worker did not complete the queued scenario (status={last_status})")

    events = run.get("events", [])
    stages = {event.get("stage") for event in events if isinstance(event, dict)}
    if not {"simulator", "broker", "ingestion"}.issubset(stages):
        raise RuntimeError(f"DEMO processing stage evidence is incomplete: {sorted(str(x) for x in stages)}")
    result = run.get("result") or {}
    dry_run = result.get("dry_run_soar") or {}
    if dry_run.get("execution_performed") is not False:
        raise RuntimeError("DEMO scenario did not preserve its DRY_RUN/no-execution guarantee")

    dashboard_status, _dashboard = request("http://127.0.0.1:3000/demo-lab")
    if dashboard_status != 200:
        raise RuntimeError(f"DEMO dashboard /demo-lab returned HTTP {dashboard_status}")

    # Exercise a second inert scenario with the worker held, then make its
    # PostgreSQL dependency unavailable while the queued messages are consumed.
    # The worker must retain the source offset and replay the run after recovery.
    recovery_scenario = "cicd-commit-runtime-mismatch"

    def publish_recovery_scenario() -> dict[str, Any]:
        recovery_status, recovery_started = request(
            base + f"/api/v1/demo/scenarios/{recovery_scenario}/run",
            method="POST",
            token=operator_token,
            payload=json.dumps({}).encode("utf-8"),
        )
        if recovery_status != 202 or not isinstance(recovery_started, dict):
            raise RuntimeError(
                f"DEMO recovery scenario returned HTTP {recovery_status}"
            )
        if recovery_started.get("tenant_id") != "DEMO" or recovery_started.get("mode") != "demo":
            raise RuntimeError("DEMO recovery scenario returned the wrong tenant/mode")
        return recovery_started

    outage = _exercise_worker_dependency_outage(
        "demo",
        dependency="postgres",
        publish=publish_recovery_scenario,
        failure_marker="SOC stream failure; retaining source offset",
    )
    recovery_started = outage["published"]
    recovery_run_id = recovery_started.get("run_id")
    if not isinstance(recovery_run_id, str) or not recovery_run_id:
        raise RuntimeError("DEMO recovery scenario did not return a run ID")

    recovery_deadline = time.monotonic() + timeout
    recovery_run: dict[str, Any] | None = None
    while time.monotonic() < recovery_deadline:
        try:
            body = expect(
                base + "/api/v1/demo/runs/" + recovery_run_id,
                token=read_token,
            )
            candidate_run = body.get("run") if isinstance(body, dict) else None
            if isinstance(candidate_run, dict):
                recovery_run = candidate_run
                if recovery_run.get("status") in {"COMPLETED", "FAILED"}:
                    break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(2)

    if not isinstance(recovery_run, dict) or recovery_run.get("status") != "COMPLETED":
        status = recovery_run.get("status") if isinstance(recovery_run, dict) else "missing"
        raise RuntimeError(f"DEMO worker did not replay its queued scenario after PostgreSQL recovery (status={status})")
    recovery_stages = {
        item.get("stage")
        for item in recovery_run.get("events", [])
        if isinstance(item, dict)
    }
    if not {"simulator", "broker", "ingestion"}.issubset(recovery_stages):
        raise RuntimeError("DEMO recovery scenario completed without all expected pipeline stages")
    recovery_dry_run = (recovery_run.get("result") or {}).get("dry_run_soar") or {}
    if recovery_dry_run.get("execution_performed") is not False:
        raise RuntimeError("DEMO recovery scenario violated the DRY_RUN/no-execution policy")

    broker_recovery_scenario = "cicd-commit-runtime-mismatch"

    def publish_broker_recovery_scenario() -> dict[str, Any]:
        broker_status, broker_started = request(
            base + f"/api/v1/demo/scenarios/{broker_recovery_scenario}/run",
            method="POST",
            token=operator_token,
            payload=json.dumps({}).encode("utf-8"),
        )
        if broker_status != 202 or not isinstance(broker_started, dict):
            raise RuntimeError(f"DEMO broker-recovery scenario returned HTTP {broker_status}")
        if broker_started.get("tenant_id") != "DEMO" or broker_started.get("mode") != "demo":
            raise RuntimeError("DEMO broker-recovery scenario returned the wrong tenant/mode")
        return broker_started

    def assert_demo_broker_event_unprocessed(published: dict[str, Any]) -> None:
        broker_run_id = published.get("run_id")
        if not isinstance(broker_run_id, str) or not broker_run_id:
            raise RuntimeError("DEMO broker-recovery scenario did not return a run ID")
        body = expect(base + "/api/v1/demo/runs/" + broker_run_id, token=read_token)
        candidate = body.get("run") if isinstance(body, dict) else None
        if not isinstance(candidate, dict):
            raise RuntimeError("DEMO broker-recovery run was not readable while Redpanda was stopped")
        items = candidate.get("events", [])
        observed = {item.get("stage") for item in items if isinstance(item, dict)}
        if candidate.get("status") == "COMPLETED" or "ingestion" in observed:
            raise RuntimeError("DEMO broker-recovery event was processed while Redpanda was stopped")

    broker_outage = _exercise_redpanda_outage(
        "demo",
        publish=publish_broker_recovery_scenario,
        assert_unprocessed=assert_demo_broker_event_unprocessed,
    )
    broker_started = broker_outage["published"]
    broker_run_id = broker_started.get("run_id")
    if not isinstance(broker_run_id, str) or not broker_run_id:
        raise RuntimeError("DEMO broker-recovery scenario did not return a run ID")

    broker_deadline = time.monotonic() + timeout
    broker_run: dict[str, Any] | None = None
    while time.monotonic() < broker_deadline:
        try:
            body = expect(base + "/api/v1/demo/runs/" + broker_run_id, token=read_token)
            candidate = body.get("run") if isinstance(body, dict) else None
            if isinstance(candidate, dict):
                broker_run = candidate
                if broker_run.get("status") in {"COMPLETED", "FAILED"}:
                    break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(2)

    if not isinstance(broker_run, dict) or broker_run.get("status") != "COMPLETED":
        status = broker_run.get("status") if isinstance(broker_run, dict) else "missing"
        raise RuntimeError(f"DEMO worker did not replay its queued scenario after Redpanda recovery (status={status})")
    broker_stages = {
        item.get("stage") for item in broker_run.get("events", []) if isinstance(item, dict)
    }
    if not {"simulator", "broker", "ingestion"}.issubset(broker_stages):
        raise RuntimeError("DEMO broker-recovery scenario completed without all expected pipeline stages")
    broker_dry_run = (broker_run.get("result") or {}).get("dry_run_soar") or {}
    if broker_dry_run.get("execution_performed") is not False:
        raise RuntimeError("DEMO broker-recovery scenario violated the DRY_RUN/no-execution policy")

    def publish_demo_rebalance_batch() -> dict[str, Any]:
        run_ids: list[str] = []
        event_ids: list[str] = []
        for scenario_item in scenarios:
            scenario_key = scenario_item.get("key")
            if not isinstance(scenario_key, str):
                raise RuntimeError("DEMO scenario catalogue returned an invalid key for rebalance test")
            publish_status, publish_body = request(
                base + f"/api/v1/demo/scenarios/{scenario_key}/run",
                method="POST",
                token=operator_token,
                payload=json.dumps({}).encode("utf-8"),
            )
            if publish_status != 202 or not isinstance(publish_body, dict):
                raise RuntimeError(f"DEMO rebalance scenario {scenario_key} returned HTTP {publish_status}")
            run_id_value = publish_body.get("run_id")
            ids = publish_body.get("record_ids")
            if not isinstance(run_id_value, str) or not isinstance(ids, list) or not ids:
                raise RuntimeError(f"DEMO rebalance scenario {scenario_key} omitted run/event IDs")
            run_ids.append(run_id_value)
            event_ids.extend(str(item) for item in ids)
        return {"run_ids": run_ids, "event_ids": event_ids}

    demo_rebalance = _exercise_consumer_group_rebalance(
        "demo",
        publish=publish_demo_rebalance_batch,
    )
    demo_rebalance_published = demo_rebalance["published"]
    demo_rebalance_ids = demo_rebalance_published["event_ids"]
    demo_rebalance_runs: list[dict[str, Any]] = []
    rebalance_deadline = time.monotonic() + max(timeout, 180)
    while time.monotonic() < rebalance_deadline:
        all_complete = True
        demo_rebalance_runs = []
        for rebalance_run_id in demo_rebalance_published["run_ids"]:
            body = expect(
                base + "/api/v1/demo/runs/" + rebalance_run_id,
                token=read_token,
            )
            candidate = body.get("run") if isinstance(body, dict) else None
            if not isinstance(candidate, dict):
                all_complete = False
                continue
            demo_rebalance_runs.append(candidate)
            if candidate.get("status") != "COMPLETED":
                all_complete = False
        if all_complete and len(demo_rebalance_runs) == len(demo_rebalance_published["run_ids"]):
            break
        time.sleep(2)
    if len(demo_rebalance_runs) != len(demo_rebalance_published["run_ids"]):
        raise RuntimeError("DEMO worker did not recover every run after consumer-group rebalance")
    if any(item.get("status") != "COMPLETED" for item in demo_rebalance_runs):
        raise RuntimeError("DEMO worker left a run incomplete after consumer-group rebalance")

    demo_ingested_ids: list[str] = []
    for candidate in demo_rebalance_runs:
        for event in candidate.get("events", []):
            if not isinstance(event, dict) or event.get("stage") != "ingestion":
                continue
            payload = event.get("payload")
            if isinstance(payload, dict) and isinstance(payload.get("record_id"), str):
                demo_ingested_ids.append(payload["record_id"])
    if sorted(demo_ingested_ids) != sorted(demo_rebalance_ids):
        raise RuntimeError("DEMO consumer-group rebalance did not ingest every event exactly once")
    demo_rebalance_restart_count_after = _compose_restart_count("demo", "demo-worker")
    demo_rebalance_worker_restarted = (
        demo_rebalance_restart_count_after > demo_rebalance["worker_restart_count_before"]
    )

    demo_abrupt_rebalance = _exercise_consumer_group_rebalance(
        "demo",
        publish=publish_demo_rebalance_batch,
        timeout=max(timeout, 180),
        member_loss="abrupt",
    )
    demo_abrupt_published = demo_abrupt_rebalance["published"]
    demo_abrupt_ids = demo_abrupt_published["event_ids"]
    demo_abrupt_runs: list[dict[str, Any]] = []
    demo_abrupt_deadline = time.monotonic() + max(timeout, 180)
    while time.monotonic() < demo_abrupt_deadline:
        all_complete = True
        demo_abrupt_runs = []
        for run_id in demo_abrupt_published["run_ids"]:
            body = expect(base + "/api/v1/demo/runs/" + run_id, token=read_token)
            candidate = body.get("run") if isinstance(body, dict) else None
            if not isinstance(candidate, dict):
                all_complete = False
                continue
            demo_abrupt_runs.append(candidate)
            if candidate.get("status") != "COMPLETED":
                all_complete = False
        if all_complete and len(demo_abrupt_runs) == len(demo_abrupt_published["run_ids"]):
            break
        time.sleep(2)
    if (
        len(demo_abrupt_runs) != len(demo_abrupt_published["run_ids"])
        or any(item.get("status") != "COMPLETED" for item in demo_abrupt_runs)
    ):
        raise RuntimeError("DEMO worker did not reclaim partitions after abrupt member loss")
    demo_abrupt_ingested_ids: list[str] = []
    for candidate in demo_abrupt_runs:
        for event in candidate.get("events", []):
            if not isinstance(event, dict) or event.get("stage") != "ingestion":
                continue
            payload = event.get("payload")
            if isinstance(payload, dict) and isinstance(payload.get("record_id"), str):
                demo_abrupt_ingested_ids.append(payload["record_id"])
    if sorted(demo_abrupt_ingested_ids) != sorted(demo_abrupt_ids):
        raise RuntimeError("DEMO worker did not ingest every record exactly once after abrupt member loss")
    demo_abrupt_restart_count_after = _compose_restart_count("demo", "demo-worker")
    if demo_abrupt_restart_count_after > demo_abrupt_rebalance["worker_restart_count_before"]:
        raise RuntimeError("DEMO original worker restarted during abrupt consumer-member loss")

    def publish_demo_backlog_burst() -> dict[str, Any]:
        published = publish_demo_rebalance_batch()
        return {**published, "event_count": len(published["event_ids"])}

    def assert_demo_backlog_held(bursts: list[dict[str, Any]]) -> None:
        for burst in bursts:
            for queued_run_id in burst["run_ids"]:
                body = expect(base + "/api/v1/demo/runs/" + queued_run_id, token=read_token)
                candidate = body.get("run") if isinstance(body, dict) else None
                if not isinstance(candidate, dict):
                    raise RuntimeError("DEMO backlog run was not readable while the worker was paused")
                stages_seen = {
                    event.get("stage")
                    for event in candidate.get("events", [])
                    if isinstance(event, dict)
                }
                if candidate.get("status") == "COMPLETED" or "ingestion" in stages_seen:
                    raise RuntimeError("DEMO backlog record became durable while the worker was paused")

    def wait_for_demo_backlog_drain(
        bursts: list[dict[str, Any]], drain_timeout: int
    ) -> dict[str, Any]:
        expected_ids = [event_id for burst in bursts for event_id in burst["event_ids"]]
        expected_runs = [run_id for burst in bursts for run_id in burst["run_ids"]]
        deadline = time.monotonic() + drain_timeout
        last_runs: list[dict[str, Any]] = []
        while time.monotonic() < deadline:
            last_runs = []
            all_completed = True
            for queued_run_id in expected_runs:
                body = expect(base + "/api/v1/demo/runs/" + queued_run_id, token=read_token)
                candidate = body.get("run") if isinstance(body, dict) else None
                if not isinstance(candidate, dict):
                    all_completed = False
                    continue
                last_runs.append(candidate)
                if candidate.get("status") != "COMPLETED":
                    all_completed = False
            if all_completed and len(last_runs) == len(expected_runs):
                break
            time.sleep(2)
        if len(last_runs) != len(expected_runs) or any(
            candidate.get("status") != "COMPLETED" for candidate in last_runs
        ):
            raise RuntimeError("DEMO worker did not drain both queued bursts before the timeout")
        ingested: list[str] = []
        for candidate in last_runs:
            for event in candidate.get("events", []):
                if not isinstance(event, dict) or event.get("stage") != "ingestion":
                    continue
                payload = event.get("payload")
                if isinstance(payload, dict) and isinstance(payload.get("record_id"), str):
                    ingested.append(payload["record_id"])
        if sorted(ingested) != sorted(expected_ids):
            raise RuntimeError("DEMO backlog drain lost or duplicated an accepted record")
        return {"persisted_event_count": len(ingested), "persisted_once": True}

    demo_backlog_drain = _exercise_worker_backlog_drain(
        "demo",
        publish_burst=publish_demo_backlog_burst,
        assert_held=assert_demo_backlog_held,
        wait_for_drain=wait_for_demo_backlog_drain,
        timeout=max(timeout, 180),
    )

    return {
        "passed": True,
        "mode": "DEMO",
        "tenant_id": "DEMO",
        "backend": health.get("backend"),
        "scenarios": len(scenarios),
        "run_id": run_id,
        "run_status": run.get("status"),
        "accepted_records": started.get("accepted_records"),
        "observed_stages": sorted(str(x) for x in stages),
        "soar_execution_performed": dry_run.get("execution_performed"),
        "dashboard_http_status": dashboard_status,
        "database_outage_recovery": {
            "scenario": recovery_scenario,
            "run_status": recovery_run.get("status"),
            "offset_retention_observed": outage["worker_offset_retention_observed"],
            "replayed_pipeline_stages": sorted(str(item) for item in recovery_stages),
            "soar_execution_performed": recovery_dry_run.get("execution_performed"),
        },
        "broker_outage_recovery": {
            "scenario": broker_recovery_scenario,
            "run_status": broker_run.get("status"),
            "record_held_while_broker_down": broker_outage["record_remained_unprocessed_while_broker_unavailable"],
            "broker_healthy_after_restart": broker_outage["broker_healthy_after_restart"],
            "worker_container_restarted": broker_outage["worker_container_restarted"],
            "replayed_pipeline_stages": sorted(str(item) for item in broker_stages),
            "soar_execution_performed": broker_dry_run.get("execution_performed"),
        },
        "consumer_group_rebalance": {
            "group_id": demo_rebalance["group_id"],
            "assigned_partitions": demo_rebalance["assigned_partitions"],
            "topic_partition_count": demo_rebalance["topic_partition_count"],
            "expected_event_count": len(demo_rebalance_ids),
            "probe_consumed_uncommitted_event": demo_rebalance["probe_consumed_event_id"],
            "probe_commits_attempted": demo_rebalance["probe_commits_attempted"],
            "all_records_persisted_once_after_rejoin": True,
            "runs_completed": len(demo_rebalance_runs),
            "worker_restart_count_before": demo_rebalance["worker_restart_count_before"],
            "worker_restart_count_after": demo_rebalance_restart_count_after,
            "worker_container_restarted": demo_rebalance_worker_restarted,
            "soar_execution_performed": False,
        },
        "backlog_drain": demo_backlog_drain,
        "abrupt_member_loss_recovery": {
            "group_id": demo_abrupt_rebalance["group_id"],
            "assigned_partitions": demo_abrupt_rebalance["assigned_partitions"],
            "topic_partition_count": demo_abrupt_rebalance["topic_partition_count"],
            "probe_consumed_uncommitted_event": demo_abrupt_rebalance["probe_consumed_event_id"],
            "probe_commits_attempted": demo_abrupt_rebalance["probe_commits_attempted"],
            "probe_killed_ungracefully": demo_abrupt_rebalance["probe_killed_ungracefully"],
            "expected_event_count": len(demo_abrupt_ids),
            "all_records_persisted_once_after_member_loss": True,
            "runs_completed": len(demo_abrupt_runs),
            "worker_restart_count_before": demo_abrupt_rebalance["worker_restart_count_before"],
            "worker_restart_count_after": demo_abrupt_restart_count_after,
            "worker_container_restarted": False,
            "soar_execution_performed": False,
        },
    }


def _exercise_live_context_correlation(
    base: str,
    *,
    ingest_token: str,
    analyst_token: str,
    read_token: str,
    timeout: int = 120,
) -> dict[str, Any]:
    """Exercise alert -> late build/telemetry/Zeek context through the real LIVE worker."""
    now = datetime.now(timezone.utc)
    scenario_id = "compose-context-" + now.strftime("%Y%m%d%H%M%S%f")
    commit_sha = "a" * 40
    timestamp = now.isoformat()

    def post_json(path: str, token: str, value: dict[str, Any]) -> dict[str, Any]:
        status, body = request(
            base + path,
            method="POST",
            token=token,
            payload=json.dumps(value, separators=(",", ":")).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        if status not in {200, 202} or not isinstance(body, dict):
            raise RuntimeError(f"LIVE {path} failed (HTTP {status}): {body}")
        return body

    code_alert = {
        "event_id": scenario_id + "-code",
        "alert_id": scenario_id + "-code-alert",
        "scenario_id": scenario_id,
        "timestamp": timestamp,
        "evidence_refs": [f"artifact://{scenario_id}/code"],
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "package/index.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.82,
        "sliced_code": "exec(userInput)",
        "commit_sha": commit_sha,
    }
    flow_alert = {
        "event_id": scenario_id + "-flow",
        "alert_id": scenario_id + "-flow-alert",
        "scenario_id": scenario_id,
        "timestamp": timestamp,
        "evidence_refs": [f"artifact://{scenario_id}/flow"],
        "commit_sha": commit_sha,
        "transport_protocol": "tcp",
        "application_protocol": "https",
        "anomaly_score": 0.91,
        "model_version": "compose-context-test-v1",
        "flow_feature_ref": f"feature://{scenario_id}/flow",
    }
    for record_type, payload in (
        ("code_alert", code_alert),
        ("flow_alert", flow_alert),
    ):
        accepted = post_json(
            "/v1/alerts",
            analyst_token,
            {"record_type": record_type, "payload": payload},
        )
        if accepted.get("accepted") is not True:
            raise RuntimeError(f"LIVE {record_type} was not accepted: {accepted}")

    def scenario_incidents() -> list[dict[str, Any]]:
        body = expect(base + "/v1/incidents?limit=100", token=read_token)
        items = body.get("items") if isinstance(body, dict) else None
        if not isinstance(items, list):
            return []
        return [
            item for item in items
            if isinstance(item, dict) and item.get("scenario_id") == scenario_id
        ]

    deadline = time.monotonic() + timeout
    initial: list[dict[str, Any]] = []
    while time.monotonic() < deadline:
        initial = scenario_incidents()
        if len(initial) == 1:
            break
        time.sleep(2)
    if len(initial) != 1:
        raise RuntimeError(
            "LIVE code+flow alerts did not create exactly one incident; "
            f"scenario={scenario_id!r}; matches={len(initial)}"
        )
    initial_incident_id = initial[0].get("incident_id")
    if not isinstance(initial_incident_id, str) or not initial_incident_id:
        raise RuntimeError("LIVE incident response omitted incident_id")

    build_context = {
        "event_id": scenario_id + "-build",
        "scenario_id": scenario_id,
        "timestamp": timestamp,
        "evidence_refs": [f"artifact://{scenario_id}/build"],
        "repository": "owner/repo",
        "commit_sha": commit_sha,
        "build_id": scenario_id + "-build-001",
        "container_id": scenario_id + "-container-001",
        "package_manager": "npm",
        "scenario_kind": "benign",
    }
    build_accepted = post_json(
        "/v1/context",
        analyst_token,
        {"record_type": "build_scenario", "payload": build_context},
    )
    if build_accepted.get("queued") is not True:
        raise RuntimeError(f"LIVE build context was not queued: {build_accepted}")

    telemetry_record = {
        "timestamp": timestamp,
        "event_type": "alert",
        "src_ip": "192.0.2.10",
        "src_port": 53000,
        "dest_ip": "198.51.100.20",
        "dest_port": 443,
        "proto": "TCP",
        "flow_id": 4170001,
        "alert": {
            "signature": "Chain2Wire late-context correlation probe",
            "category": "Potentially Bad Traffic",
            "severity": 1,
        },
        "app_proto": "tls",
    }
    telemetry_raw = (json.dumps(telemetry_record, separators=(",", ":")) + "\n").encode("utf-8")
    telemetry_status, telemetry_accepted = request(
        base + "/v1/telemetry",
        method="POST",
        token=ingest_token,
        payload=telemetry_raw,
        headers={
            "X-Source-Format": "suricata-eve-json",
            "X-Source-Name": "compose-context-suricata-eve.json",
            "X-Scenario-ID": scenario_id,
            "Content-Type": "application/json",
        },
    )
    if (
        telemetry_status not in {202, 207}
        or not isinstance(telemetry_accepted, dict)
        or telemetry_accepted.get("accepted", 0) != 1
    ):
        raise RuntimeError(
            f"LIVE context telemetry upload failed (HTTP {telemetry_status}): {telemetry_accepted}"
        )
    telemetry_ids = telemetry_accepted.get("event_ids")
    if not isinstance(telemetry_ids, list) or len(telemetry_ids) != 1:
        raise RuntimeError("LIVE context telemetry upload omitted its stable event ID")
    telemetry_event_id = telemetry_ids[0]

    zeek_record = {
        "ts": now.timestamp() + 1.0,
        "uid": "C-COMPOSE-CONTEXT-417",
        "id.orig_h": "192.0.2.10",
        "id.orig_p": 53000,
        "id.resp_h": "198.51.100.20",
        "id.resp_p": 443,
        "proto": "tcp",
        "service": "ssl",
    }
    zeek_raw = (json.dumps(zeek_record, separators=(",", ":")) + "\n").encode("utf-8")
    zeek_status, zeek_accepted = request(
        base + "/v1/telemetry",
        method="POST",
        token=ingest_token,
        payload=zeek_raw,
        headers={
            "X-Source-Format": "zeek-jsonl",
            "X-Source-Name": "compose-context-conn.log.jsonl",
            "X-Scenario-ID": scenario_id,
            "Content-Type": "application/x-ndjson",
        },
    )
    if (
        zeek_status not in {202, 207}
        or not isinstance(zeek_accepted, dict)
        or zeek_accepted.get("record_type") != "zeek_connection"
        or zeek_accepted.get("accepted", 0) != 1
    ):
        raise RuntimeError(f"LIVE Zeek context upload failed (HTTP {zeek_status}): {zeek_accepted}")
    zeek_ids = zeek_accepted.get("event_ids")
    if not isinstance(zeek_ids, list) or len(zeek_ids) != 1:
        raise RuntimeError("LIVE Zeek upload omitted its stable event ID")
    zeek_event_id = zeek_ids[0]

    deadline = time.monotonic() + timeout
    final_incident: dict[str, Any] | None = None
    association: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        matches = scenario_incidents()
        if len(matches) == 1:
            candidate = matches[0]
            associations = candidate.get("contextual_associations")
            if isinstance(associations, list):
                association = next(
                    (
                        item for item in associations
                        if isinstance(item, dict)
                        and item.get("source_record_id") == telemetry_event_id
                        and item.get("target_record_id") == zeek_event_id
                        and item.get("status") == "matched"
                    ),
                    None,
                )
            if association is not None:
                final_incident = candidate
                break
        time.sleep(2)

    if final_incident is None or association is None:
        raise RuntimeError(
            "LIVE worker did not enrich the existing incident with the matched telemetry/Zeek association; "
            f"scenario={scenario_id!r}; telemetry_event_id={telemetry_event_id!r}; "
            f"zeek_event_id={zeek_event_id!r}; matches={scenario_incidents()!r}"
        )
    if final_incident.get("incident_id") != initial_incident_id:
        raise RuntimeError("LIVE late context changed the incident ID instead of enriching the existing case")
    if "commit_sha" not in (final_incident.get("matched_keys") or []):
        raise RuntimeError("LIVE incident omitted the explicit commit_sha provenance key")
    if "source_timestamp_within_window" not in (association.get("matched_fields") or []):
        raise RuntimeError("LIVE network context association omitted its bounded source-time match")

    detail = expect(
        base + "/v1/incidents/" + initial_incident_id,
        token=read_token,
    )
    detail_incident = detail.get("incident") if isinstance(detail, dict) else None
    if not isinstance(detail_incident, dict):
        raise RuntimeError("LIVE incident detail response omitted the incident object")
    evidence = detail_incident.get("evidence")
    evidence_event_ids = _validate_incident_evidence_links(
        evidence,
        required_event_ids={telemetry_event_id, zeek_event_id},
    )
    evidence_types = {
        item.get("event_type")
        for item in evidence
        if isinstance(item, dict) and isinstance(item.get("event_type"), str)
    } if isinstance(evidence, list) else set()
    required_evidence = {
        "code_alert", "flow_alert", "build_scenario",
        "security_telemetry", "zeek_connection",
    }
    if not required_evidence.issubset(evidence_types):
        raise RuntimeError(
            "LIVE incident evidence omitted late-arriving context records: "
            f"missing={sorted(required_evidence - evidence_types)!r}"
        )
    detail_associations = detail_incident.get("contextual_associations")
    if not isinstance(detail_associations, list) or not any(
        isinstance(item, dict)
        and item.get("source_record_id") == telemetry_event_id
        and item.get("target_record_id") == zeek_event_id
        and item.get("status") == "matched"
        for item in detail_associations
    ):
        raise RuntimeError("LIVE incident detail omitted its persisted network context association")
    final_matches = scenario_incidents()
    if len(final_matches) != 1:
        raise RuntimeError(
            "LIVE late context created duplicate incidents for one investigation scope"
        )

    return {
        "scenario_id": scenario_id,
        "incident_id": initial_incident_id,
        "stable_incident_identity": True,
        "single_incident_after_context": True,
        "evidence_types": sorted(evidence_types),
        "evidence_event_ids": sorted(evidence_event_ids),
        "telemetry_event_id": telemetry_event_id,
        "zeek_event_id": zeek_event_id,
        "contextual_association": association,
        "explicit_provenance_keys": final_incident.get("matched_keys", []),
    }


def verify_live(timeout: int = 180) -> dict[str, Any]:
    base = os.getenv("LIVE_CI_API_URL", "http://127.0.0.1:8010").rstrip("/")
    live_env = read_dotenv(".env.live")
    ingest_token = make_ci_jwt("Ingestor", live_env)
    read_token = make_ci_jwt("Read-Only", live_env)
    analyst_token = make_ci_jwt("Analyst", live_env)

    deadline = time.monotonic() + 120
    initial_health: dict[str, Any] | None = None
    last_health: dict[str, Any] | None = None
    last_health_error: str | None = None
    while time.monotonic() < deadline:
        try:
            candidate = expect(base + "/healthz")
            if isinstance(candidate, dict):
                last_health = {
                    key: candidate.get(key)
                    for key in (
                        "status", "service", "mode", "tenant_id",
                        "database_ready", "worker_ready", "demo_store_connected",
                    )
                }
                if candidate.get("database_ready") is True:
                    initial_health = candidate
                    break
            else:
                last_health_error = f"unexpected health response type: {type(candidate).__name__}"
        except Exception as exc:
            last_health_error = f"{type(exc).__name__}: {str(exc)[:180]}"
        time.sleep(3)
    if initial_health is None:
        raise RuntimeError(
            "LIVE API did not become ready with its isolated database/object store; "
            f"last_health={last_health!r}; last_error={last_health_error!r}"
        )

    now = datetime.now(timezone.utc).isoformat()
    record = {
        "timestamp": now,
        "event_type": "alert",
        "src_ip": "203.0.113.10",
        "src_port": 53001,
        "dest_ip": "198.51.100.53",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 987654321,
        "alert": {
            "signature": "Chain2Wire CI synthetic DNS alert",
            "category": "Potentially Bad Traffic",
            "severity": 1,
        },
        "app_proto": "dns",
        "custom_sensor": "chain2wire-compose-ci",
    }
    raw = (json.dumps(record, separators=(",", ":")) + "\n").encode("utf-8")
    ingest_headers = {
        "X-Source-Format": "auto",
        "X-Source-Name": "chain2wire-compose-ci-suricata.jsonl",
        "Content-Type": "application/x-ndjson",
    }
    ingest_status, accepted = request(
        base + "/v1/telemetry",
        method="POST",
        token=ingest_token,
        payload=raw,
        headers=ingest_headers,
    )
    if ingest_status not in {202, 207} or not isinstance(accepted, dict) or accepted.get("accepted", 0) < 1:
        raise RuntimeError(f"LIVE telemetry submission failed (HTTP {ingest_status}): {accepted}")
    raw_sha = (accepted.get("raw_object") or {}).get("sha256")
    if not isinstance(raw_sha, str) or len(raw_sha) != 64:
        raise RuntimeError("LIVE API did not return the stored raw object SHA-256")

    deadline = time.monotonic() + timeout
    found: dict[str, Any] | None = None
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        events_body = expect(base + "/v1/events?limit=100", token=read_token)
        items = events_body.get("items") if isinstance(events_body, dict) else None
        if isinstance(items, list):
            found = next((item for item in items if item.get("raw_sha256") == raw_sha), None)
        candidate_health = expect(base + "/healthz")
        if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
            health = candidate_health
        if found is not None and health is not None:
            break
        time.sleep(3)

    if found is None:
        raise RuntimeError("LIVE worker did not persist the submitted event into the LIVE PostgreSQL event store")
    if health is None:
        raise RuntimeError("LIVE worker heartbeat did not become healthy after processing the submitted event")

    context_correlation = _exercise_live_context_correlation(
        base,
        ingest_token=ingest_token,
        analyst_token=analyst_token,
        read_token=read_token,
        timeout=timeout,
    )

    dashboard_status, _dashboard = request("http://127.0.0.1:3000/live")
    if dashboard_status != 200:
        raise RuntimeError(f"LIVE dashboard /live returned HTTP {dashboard_status}")

    jwt_revocation, revoked_read_token, revocation_admin_token = (
        _exercise_live_jwt_revocation(base, live_env)
    )

    raw_object = accepted.get("raw_object")
    if (
        not isinstance(raw_object, dict)
        or not isinstance(raw_object.get("bucket"), str)
        or not isinstance(raw_object.get("key"), str)
        or raw_object.get("sha256") != raw_sha
        or not isinstance(raw_object.get("size_bytes"), int)
    ):
        raise RuntimeError("LIVE API returned an incomplete raw-object reference")

    # Create a second distinct raw object while the worker is paused, stop
    # PostgreSQL before the worker resumes, and prove the worker keeps its
    # Kafka offset until the database is restored.
    outage_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "alert",
        "src_ip": "203.0.113.11",
        "src_port": 53002,
        "dest_ip": "198.51.100.54",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 987654322,
        "alert": {
            "signature": "Chain2Wire worker outage recovery probe",
            "category": "Potentially Bad Traffic",
            "severity": 2,
        },
        "app_proto": "dns",
        "custom_sensor": "chain2wire-compose-ci-outage-recovery",
    }
    outage_raw = (json.dumps(outage_record, separators=(",", ":")) + "\n").encode("utf-8")

    def publish_live_outage_record() -> dict[str, Any]:
        outage_status, outage_accepted = request(
            base + "/v1/telemetry",
            method="POST",
            token=ingest_token,
            payload=outage_raw,
            headers={
                "X-Source-Format": "auto",
                "X-Source-Name": "chain2wire-compose-ci-outage-recovery.jsonl",
                "Content-Type": "application/x-ndjson",
            },
        )
        if (
            outage_status not in {202, 207}
            or not isinstance(outage_accepted, dict)
            or outage_accepted.get("accepted", 0) < 1
        ):
            raise RuntimeError(f"LIVE outage-recovery telemetry submission failed (HTTP {outage_status})")
        return outage_accepted

    outage = _exercise_worker_dependency_outage(
        "live",
        dependency="postgres",
        publish=publish_live_outage_record,
        failure_marker="LIVE processing failed; retaining broker offset",
    )
    outage_accepted = outage["published"]
    outage_raw_sha = (outage_accepted.get("raw_object") or {}).get("sha256")
    if not isinstance(outage_raw_sha, str) or len(outage_raw_sha) != 64:
        raise RuntimeError("LIVE outage-recovery API response did not include the raw SHA-256")

    outage_deadline = time.monotonic() + timeout
    outage_matches: list[dict[str, Any]] = []
    outage_health: dict[str, Any] | None = None
    while time.monotonic() < outage_deadline:
        try:
            events_body = expect(base + "/v1/events?limit=100", token=read_token)
            items = events_body.get("items") if isinstance(events_body, dict) else None
            if isinstance(items, list):
                outage_matches = [
                    item for item in items if item.get("raw_sha256") == outage_raw_sha
                ]
            candidate_health = expect(base + "/healthz")
            if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
                outage_health = candidate_health
            if len(outage_matches) == 1 and outage_health is not None:
                break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(2)
    if len(outage_matches) != 1:
        raise RuntimeError(
            "LIVE worker did not persist exactly one outage-recovery record after PostgreSQL returned"
        )
    if outage_health is None:
        raise RuntimeError("LIVE worker heartbeat did not recover after the PostgreSQL outage")

    # Re-submit the exact same bytes after recovery. The raw content hash and
    # row identity must be stable; wait for the worker's processed counter to
    # advance, then prove PostgreSQL still contains exactly one event.
    overview_before_duplicate = expect(
        base + "/v1/overview", token=read_token
    )
    worker_before_duplicate = overview_before_duplicate.get("worker", {})
    processed_before_duplicate = worker_before_duplicate.get("processed_count", 0)
    duplicate_status, duplicate_accepted = request(
        base + "/v1/telemetry",
        method="POST",
        token=ingest_token,
        payload=outage_raw,
        headers={
            "X-Source-Format": "auto",
            "X-Source-Name": "chain2wire-compose-ci-outage-recovery.jsonl",
            "Content-Type": "application/x-ndjson",
        },
    )
    if (
        duplicate_status not in {202, 207}
        or not isinstance(duplicate_accepted, dict)
        or (duplicate_accepted.get("raw_object") or {}).get("sha256") != outage_raw_sha
    ):
        raise RuntimeError("LIVE duplicate upload did not preserve the original content identity")

    duplicate_deadline = time.monotonic() + 60
    duplicate_processed = False
    duplicate_count: int | None = None
    while time.monotonic() < duplicate_deadline:
        overview_after_duplicate = expect(
            base + "/v1/overview", token=read_token
        )
        worker_after_duplicate = overview_after_duplicate.get("worker", {})
        processed_after_duplicate = worker_after_duplicate.get("processed_count", 0)
        events_after_duplicate = expect(
            base + "/v1/events?limit=100", token=read_token
        )
        duplicate_items = (
            events_after_duplicate.get("items")
            if isinstance(events_after_duplicate, dict) else None
        )
        duplicate_count = (
            sum(1 for item in duplicate_items if item.get("raw_sha256") == outage_raw_sha)
            if isinstance(duplicate_items, list) else None
        )
        if processed_after_duplicate > processed_before_duplicate and duplicate_count is not None:
            duplicate_processed = True
            break
        time.sleep(2)

    if not duplicate_processed:
        raise RuntimeError("LIVE worker did not acknowledge processing the duplicate upload")
    if duplicate_count != 1:
        raise RuntimeError(
            f"LIVE duplicate upload created {duplicate_count!r} matching event records; expected exactly one"
        )

    # Test a real MinIO service interruption in the disposable LIVE Compose
    # stack. Pause the worker, accept/upload a second unique raw object, stop
    # MinIO, then resume the worker. Require the S3 SDK's EndpointConnectionError
    # and broker-offset retention; after MinIO starts again, require exactly one
    # persisted event with the original raw SHA-256.
    object_store_outage_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "alert",
        "src_ip": "203.0.113.12",
        "src_port": 53003,
        "dest_ip": "198.51.100.55",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 987654323,
        "alert": {
            "signature": "Chain2Wire LIVE MinIO outage recovery probe",
            "category": "Potentially Bad Traffic",
            "severity": 2,
        },
        "app_proto": "dns",
        "custom_sensor": "chain2wire-compose-ci-minio-outage-recovery",
    }
    object_store_outage_raw = (
        json.dumps(object_store_outage_record, separators=(",", ":")) + "\n"
    ).encode("utf-8")

    def publish_live_object_store_outage_record() -> dict[str, Any]:
        object_status, object_accepted = request(
            base + "/v1/telemetry",
            method="POST",
            token=ingest_token,
            payload=object_store_outage_raw,
            headers={
                "X-Source-Format": "auto",
                "X-Source-Name": "chain2wire-compose-ci-minio-outage-recovery.jsonl",
                "Content-Type": "application/x-ndjson",
            },
        )
        if (
            object_status not in {202, 207}
            or not isinstance(object_accepted, dict)
            or object_accepted.get("accepted", 0) < 1
        ):
            raise RuntimeError(
                f"LIVE MinIO outage-recovery telemetry submission failed (HTTP {object_status})"
            )
        return object_accepted

    object_store_outage = _exercise_worker_dependency_outage(
        "live",
        dependency="minio",
        publish=publish_live_object_store_outage_record,
        failure_marker="LIVE processing failed; retaining broker offset",
        cause_marker="EndpointConnectionError",
        timeout=90,
    )
    object_store_raw_sha = (
        object_store_outage.get("published", {}).get("raw_object", {}).get("sha256")
    )
    if not isinstance(object_store_raw_sha, str) or len(object_store_raw_sha) != 64:
        raise RuntimeError("LIVE MinIO outage-recovery response did not include the raw SHA-256")

    object_store_deadline = time.monotonic() + max(timeout, 180)
    object_store_matches: list[dict[str, Any]] = []
    object_store_health: dict[str, Any] | None = None
    while time.monotonic() < object_store_deadline:
        try:
            events_body = expect(base + "/v1/events?limit=100", token=read_token)
            items = events_body.get("items") if isinstance(events_body, dict) else None
            if isinstance(items, list):
                object_store_matches = [
                    item for item in items if item.get("raw_sha256") == object_store_raw_sha
                ]
            candidate_health = expect(base + "/healthz")
            if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
                object_store_health = candidate_health
            if len(object_store_matches) == 1 and object_store_health is not None:
                break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(2)
    if len(object_store_matches) != 1:
        raise RuntimeError(
            "LIVE worker did not persist exactly one MinIO-outage record after object-store recovery"
        )
    if object_store_health is None:
        raise RuntimeError("LIVE worker heartbeat did not recover after the MinIO outage")

    # Stop the selected disposable Redpanda service while a new LIVE record
    # is queued. The worker must not persist it while the broker is unavailable;
    # after broker recovery, exactly one event with the original SHA-256 must
    # become durable and the worker heartbeat must be ready.
    broker_outage_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "alert",
        "src_ip": "203.0.113.13",
        "src_port": 53004,
        "dest_ip": "198.51.100.56",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 987654324,
        "alert": {
            "signature": "Chain2Wire LIVE Redpanda outage recovery probe",
            "category": "Potentially Bad Traffic",
            "severity": 2,
        },
        "app_proto": "dns",
        "custom_sensor": "chain2wire-compose-ci-redpanda-outage-recovery",
    }
    broker_outage_raw = (json.dumps(broker_outage_record, separators=(",", ":")) + "\n").encode("utf-8")

    def publish_live_broker_outage_record() -> dict[str, Any]:
        broker_status, broker_accepted = request(
            base + "/v1/telemetry",
            method="POST",
            token=ingest_token,
            payload=broker_outage_raw,
            headers={
                "X-Source-Format": "auto",
                "X-Source-Name": "chain2wire-compose-ci-redpanda-outage-recovery.jsonl",
                "Content-Type": "application/x-ndjson",
            },
        )
        if (
            broker_status not in {202, 207}
            or not isinstance(broker_accepted, dict)
            or broker_accepted.get("accepted", 0) < 1
        ):
            raise RuntimeError(f"LIVE Redpanda outage-recovery telemetry submission failed (HTTP {broker_status})")
        return broker_accepted

    def assert_live_broker_event_unprocessed(published: dict[str, Any]) -> None:
        expected_sha = (published.get("raw_object") or {}).get("sha256")
        if not isinstance(expected_sha, str) or len(expected_sha) != 64:
            raise RuntimeError("LIVE Redpanda outage-recovery response did not include the raw SHA-256")
        body = expect(base + "/v1/events?limit=100", token=read_token)
        items = body.get("items") if isinstance(body, dict) else None
        if isinstance(items, list) and any(item.get("raw_sha256") == expected_sha for item in items):
            raise RuntimeError("LIVE event was persisted while Redpanda was stopped")

    broker_outage = _exercise_redpanda_outage(
        "live",
        publish=publish_live_broker_outage_record,
        assert_unprocessed=assert_live_broker_event_unprocessed,
        timeout=90,
    )
    broker_raw_sha = (
        broker_outage.get("published", {}).get("raw_object", {}).get("sha256")
    )
    if not isinstance(broker_raw_sha, str) or len(broker_raw_sha) != 64:
        raise RuntimeError("LIVE Redpanda outage-recovery response did not include the raw SHA-256")

    broker_deadline = time.monotonic() + max(timeout, 180)
    broker_matches: list[dict[str, Any]] = []
    broker_health: dict[str, Any] | None = None
    while time.monotonic() < broker_deadline:
        try:
            events_body = expect(base + "/v1/events?limit=100", token=read_token)
            items = events_body.get("items") if isinstance(events_body, dict) else None
            if isinstance(items, list):
                broker_matches = [
                    item for item in items if item.get("raw_sha256") == broker_raw_sha
                ]
            candidate_health = expect(base + "/healthz")
            if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
                broker_health = candidate_health
            if len(broker_matches) == 1 and broker_health is not None:
                break
        except Exception as poll_exc:
            logger.debug("transient Compose integration poll failed (%s)", type(poll_exc).__name__)
        time.sleep(2)
    if len(broker_matches) != 1:
        raise RuntimeError(
            "LIVE worker did not persist exactly one Redpanda-outage record after broker recovery"
        )
    if broker_health is None:
        raise RuntimeError("LIVE worker heartbeat did not recover after the Redpanda outage")

    rebalance_cycle = 0

    def publish_live_rebalance_batch() -> dict[str, Any]:
        nonlocal rebalance_cycle
        rebalance_cycle += 1
        rebalance_raw_lines = []
        for index in range(24):
            item = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": "alert",
                "src_ip": "203.0.113.44",
                "src_port": 54000 + index,
                "dest_ip": "198.51.100.88",
                "dest_port": 53,
                "proto": "UDP",
                "flow_id": 987655000 + (rebalance_cycle * 1000) + index,
                "alert": {
                    "signature": f"Chain2Wire LIVE consumer-group rebalance cycle {rebalance_cycle} probe {index:02d}",
                    "category": "Potentially Bad Traffic",
                    "severity": 2,
                },
                "app_proto": "dns",
                "custom_sensor": f"chain2wire-compose-ci-consumer-group-rebalance-cycle-{rebalance_cycle}",
            }
            rebalance_raw_lines.append(json.dumps(item, separators=(",", ":")))
        rebalance_raw = ("\n".join(rebalance_raw_lines) + "\n").encode("utf-8")
        rebalance_status, accepted_body = request(
            base + "/v1/telemetry",
            method="POST",
            token=ingest_token,
            payload=rebalance_raw,
            headers={
                "X-Source-Format": "auto",
                "X-Source-Name": f"chain2wire-compose-ci-consumer-group-rebalance-cycle-{rebalance_cycle}.jsonl",
                "Content-Type": "application/x-ndjson",
            },
        )
        event_ids = accepted_body.get("event_ids") if isinstance(accepted_body, dict) else None
        if (
            rebalance_status not in {202, 207}
            or not isinstance(event_ids, list)
            or len(event_ids) != len(rebalance_raw_lines)
        ):
            raise RuntimeError(f"LIVE consumer-group rebalance batch was not fully queued (HTTP {rebalance_status})")
        return {"event_ids": event_ids, "raw_sha256": (accepted_body.get("raw_object") or {}).get("sha256")}

    live_rebalance = _exercise_consumer_group_rebalance(
        "live",
        publish=publish_live_rebalance_batch,
    )
    live_rebalance_published = live_rebalance["published"]
    live_rebalance_ids = live_rebalance_published["event_ids"]
    live_rebalance_deadline = time.monotonic() + max(timeout, 180)
    live_rebalance_items: list[dict[str, Any]] = []
    live_rebalance_health: dict[str, Any] | None = None
    while time.monotonic() < live_rebalance_deadline:
        body = expect(base + "/v1/events?limit=100", token=read_token)
        current_items = body.get("items") if isinstance(body, dict) else None
        if isinstance(current_items, list):
            live_rebalance_items = [
                item for item in current_items if item.get("event_id") in set(live_rebalance_ids)
            ]
        candidate_health = expect(base + "/healthz")
        if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
            live_rebalance_health = candidate_health
        counts: dict[str, int] = {}
        for item in live_rebalance_items:
            key = item.get("event_id")
            if isinstance(key, str):
                counts[key] = counts.get(key, 0) + 1
        if (
            all(counts.get(event_id) == 1 for event_id in live_rebalance_ids)
            and live_rebalance_health is not None
        ):
            break
        time.sleep(2)
    rebalance_counts: dict[str, int] = {}
    for item in live_rebalance_items:
        key = item.get("event_id")
        if isinstance(key, str):
            rebalance_counts[key] = rebalance_counts.get(key, 0) + 1
    if not all(rebalance_counts.get(event_id) == 1 for event_id in live_rebalance_ids):
        raise RuntimeError("LIVE worker did not persist every rebalance record exactly once after rejoin")
    if live_rebalance_health is None:
        raise RuntimeError("LIVE worker heartbeat did not recover after consumer-group rebalance")
    live_rebalance_restart_count_after = _compose_restart_count("live", "live-worker")
    live_rebalance_worker_restarted = (
        live_rebalance_restart_count_after > live_rebalance["worker_restart_count_before"]
    )

    live_abrupt_rebalance = _exercise_consumer_group_rebalance(
        "live",
        publish=publish_live_rebalance_batch,
        timeout=max(timeout, 180),
        member_loss="abrupt",
    )
    live_abrupt_ids = live_abrupt_rebalance["published"]["event_ids"]
    live_abrupt_deadline = time.monotonic() + max(timeout, 180)
    live_abrupt_items: list[dict[str, Any]] = []
    live_abrupt_health: dict[str, Any] | None = None
    while time.monotonic() < live_abrupt_deadline:
        body = expect(base + "/v1/events?limit=100", token=read_token)
        current_items = body.get("items") if isinstance(body, dict) else None
        if isinstance(current_items, list):
            live_abrupt_items = [
                item for item in current_items if item.get("event_id") in set(live_abrupt_ids)
            ]
        candidate_health = expect(base + "/healthz")
        if candidate_health.get("status") == "ok" and candidate_health.get("worker_ready") is True:
            live_abrupt_health = candidate_health
        counts: dict[str, int] = {}
        for item in live_abrupt_items:
            key = item.get("event_id")
            if isinstance(key, str):
                counts[key] = counts.get(key, 0) + 1
        if all(counts.get(event_id) == 1 for event_id in live_abrupt_ids) and live_abrupt_health is not None:
            break
        time.sleep(2)
    live_abrupt_counts: dict[str, int] = {}
    for item in live_abrupt_items:
        key = item.get("event_id")
        if isinstance(key, str):
            live_abrupt_counts[key] = live_abrupt_counts.get(key, 0) + 1
    if not all(live_abrupt_counts.get(event_id) == 1 for event_id in live_abrupt_ids):
        raise RuntimeError("LIVE worker did not persist every record exactly once after abrupt member loss")
    if live_abrupt_health is None:
        raise RuntimeError("LIVE worker heartbeat did not recover after abrupt consumer-member loss")
    live_abrupt_restart_count_after = _compose_restart_count("live", "live-worker")
    if live_abrupt_restart_count_after > live_abrupt_rebalance["worker_restart_count_before"]:
        raise RuntimeError("LIVE original worker restarted during abrupt consumer-member loss")

    def publish_live_backlog_burst() -> dict[str, Any]:
        published = publish_live_rebalance_batch()
        return {**published, "event_count": len(published["event_ids"])}

    def assert_live_backlog_held(bursts: list[dict[str, Any]]) -> None:
        expected_ids = {
            event_id for burst in bursts for event_id in burst["event_ids"]
        }
        body = expect(base + "/v1/events?limit=100", token=read_token)
        current_items = body.get("items") if isinstance(body, dict) else None
        if not isinstance(current_items, list):
            raise RuntimeError("LIVE event listing returned an invalid response while the worker was paused")
        if any(
            isinstance(item, dict) and item.get("event_id") in expected_ids
            for item in current_items
        ):
            raise RuntimeError("LIVE backlog record became durable while the worker was paused")

    def wait_for_live_backlog_drain(
        bursts: list[dict[str, Any]], drain_timeout: int
    ) -> dict[str, Any]:
        expected_ids = [
            event_id for burst in bursts for event_id in burst["event_ids"]
        ]
        expected_set = set(expected_ids)
        deadline = time.monotonic() + drain_timeout
        final_counts: dict[str, int] = {}
        ready = False
        while time.monotonic() < deadline:
            body = expect(base + "/v1/events?limit=100", token=read_token)
            current_items = body.get("items") if isinstance(body, dict) else None
            matches = [
                item for item in current_items
                if isinstance(item, dict) and item.get("event_id") in expected_set
            ] if isinstance(current_items, list) else []
            final_counts = {}
            for item in matches:
                event_id = item.get("event_id")
                if isinstance(event_id, str):
                    final_counts[event_id] = final_counts.get(event_id, 0) + 1
            health = expect(base + "/healthz")
            ready = health.get("status") == "ok" and health.get("worker_ready") is True
            if ready and all(final_counts.get(event_id) == 1 for event_id in expected_ids):
                break
            time.sleep(2)
        if not ready or not all(final_counts.get(event_id) == 1 for event_id in expected_ids):
            missing = sum(1 for event_id in expected_ids if final_counts.get(event_id, 0) == 0)
            duplicates = sum(1 for event_id in expected_ids if final_counts.get(event_id, 0) > 1)
            raise RuntimeError(
                f"LIVE backlog did not drain exactly once before timeout (missing={missing}, duplicates={duplicates})"
            )
        return {"persisted_event_count": sum(final_counts.values()), "persisted_once": True}

    live_backlog_drain = _exercise_worker_backlog_drain(
        "live",
        publish_burst=publish_live_backlog_burst,
        assert_held=assert_live_backlog_held,
        wait_for_drain=wait_for_live_backlog_drain,
        timeout=max(timeout, 180),
    )

    # Exercise service recovery with real container restarts after the test
    # event has been durably acknowledged. Volumes must retain the event and
    # the content-addressed raw object, and the worker must heartbeat again.
    restarted_services = (
        "live-postgres", "live-minio", "redpanda", "live-worker", "live-api"
    )
    _restart_live_services(restarted_services)
    recovered_health = _wait_for_live_recovery(base, timeout=max(timeout, 180))

    restored_events = expect(base + "/v1/events?limit=500", token=read_token)
    restored_items = restored_events.get("items") if isinstance(restored_events, dict) else None
    restored_record = (
        next((item for item in restored_items if item.get("raw_sha256") == raw_sha), None)
        if isinstance(restored_items, list) else None
    )
    if restored_record is None:
        raise RuntimeError("LIVE PostgreSQL event was not present after database and worker restart")

    restored_context_detail = expect(
        base + "/v1/incidents/" + context_correlation["incident_id"],
        token=read_token,
    )
    restored_context_incident = (
        restored_context_detail.get("incident")
        if isinstance(restored_context_detail, dict) else None
    )
    if not isinstance(restored_context_incident, dict):
        raise RuntimeError("LIVE contextual incident did not survive PostgreSQL/API restart")
    restored_context_associations = restored_context_incident.get("contextual_associations")
    expected_association = context_correlation.get("contextual_association")
    expected_association_id = (
        expected_association.get("association_id")
        if isinstance(expected_association, dict) else None
    )
    if not isinstance(restored_context_associations, list) or not any(
        isinstance(item, dict)
        and item.get("association_id") == expected_association_id
        and item.get("status") == "matched"
        for item in restored_context_associations
    ):
        raise RuntimeError("LIVE contextual association did not survive PostgreSQL/API restart")
    restored_context_evidence = restored_context_incident.get("evidence")
    restored_evidence_event_ids = _validate_incident_evidence_links(
        restored_context_evidence,
        required_event_ids={context_correlation["telemetry_event_id"], context_correlation["zeek_event_id"]},
    )
    restored_context_evidence_types = {
        item.get("event_type")
        for item in restored_context_evidence
        if isinstance(item, dict) and isinstance(item.get("event_type"), str)
    } if isinstance(restored_context_evidence, list) else set()
    expected_context_evidence_types = set(context_correlation.get("evidence_types", []))
    if not expected_context_evidence_types.issubset(restored_context_evidence_types):
        raise RuntimeError("LIVE contextual evidence links did not survive PostgreSQL/API restart")

    _verify_live_raw_object_after_restart(
        bucket=raw_object["bucket"],
        key=raw_object["key"],
        sha256=raw_sha,
        size_bytes=raw_object["size_bytes"],
    )
    recovered_dashboard_status, _ = request("http://127.0.0.1:3000/live")
    if recovered_dashboard_status != 200:
        raise RuntimeError(
            f"LIVE dashboard /live returned HTTP {recovered_dashboard_status} after restart"
        )

    # The revocation must survive a real PostgreSQL and API restart; the
    # operator Admin credential must remain valid throughout that restart.
    revoked_after_restart_status, revoked_after_restart_body = request(
        base + "/v1/overview", token=revoked_read_token
    )
    if (
        revoked_after_restart_status != 401
        or not isinstance(revoked_after_restart_body, dict)
        or revoked_after_restart_body.get("detail") != "JWT has been revoked"
    ):
        raise RuntimeError("LIVE token revocation did not survive PostgreSQL/API restart")
    admin_after_restart = expect(base + "/v1/overview", token=revocation_admin_token)
    if admin_after_restart.get("tenant_id") != "LIVE":
        raise RuntimeError("LIVE Admin access did not survive PostgreSQL/API restart")
    jwt_revocation["revocation_survived_postgres_api_restart"] = True
    jwt_revocation["admin_authorized_after_restart"] = True

    return {
        "passed": True,
        "mode": "LIVE",
        "tenant_id": "LIVE",
        "accepted": accepted.get("accepted"),
        "raw_sha256": raw_sha,
        "persisted_event_id": found.get("event_id"),
        "context_correlation": context_correlation,
        "raw_object": {
            "bucket": raw_object["bucket"],
            "key": raw_object["key"],
            "sha256": raw_object["sha256"],
            "size_bytes": raw_object["size_bytes"],
        },
        "worker_ready": recovered_health.get("worker_ready"),
        "dashboard_http_status": recovered_dashboard_status,
        "jwt_revocation": jwt_revocation,
        "database_outage_recovery": {
            "raw_sha256": outage_raw_sha,
            "offset_retention_observed": outage["worker_offset_retention_observed"],
            "record_persisted_after_database_recovery": len(outage_matches) == 1,
            "duplicate_upload_processed": duplicate_processed,
            "matching_records_after_duplicate": duplicate_count,
            "worker_ready_after_recovery": outage_health.get("worker_ready"),
        },
        "object_store_outage_recovery": {
            "raw_sha256": object_store_raw_sha,
            "offset_retention_observed": object_store_outage["worker_offset_retention_observed"],
            "endpoint_connection_error_observed": object_store_outage["failure_cause_marker_observed"] == "EndpointConnectionError",
            "record_persisted_after_object_store_recovery": len(object_store_matches) == 1,
            "worker_ready_after_recovery": object_store_health.get("worker_ready"),
        },
        "broker_outage_recovery": {
            "raw_sha256": broker_raw_sha,
            "record_held_while_broker_down": broker_outage["record_remained_unprocessed_while_broker_unavailable"],
            "broker_healthy_after_restart": broker_outage["broker_healthy_after_restart"],
            "worker_container_restarted": broker_outage["worker_container_restarted"],
            "record_persisted_after_broker_recovery": len(broker_matches) == 1,
            "worker_ready_after_recovery": broker_health.get("worker_ready"),
        },
        "consumer_group_rebalance": {
            "group_id": live_rebalance["group_id"],
            "assigned_partitions": live_rebalance["assigned_partitions"],
            "topic_partition_count": live_rebalance["topic_partition_count"],
            "expected_event_count": len(live_rebalance_ids),
            "probe_consumed_uncommitted_event": live_rebalance["probe_consumed_event_id"],
            "probe_commits_attempted": live_rebalance["probe_commits_attempted"],
            "all_records_persisted_once_after_rejoin": True,
            "worker_restart_count_before": live_rebalance["worker_restart_count_before"],
            "worker_restart_count_after": live_rebalance_restart_count_after,
            "worker_container_restarted": live_rebalance_worker_restarted,
        },
        "backlog_drain": live_backlog_drain,
        "abrupt_member_loss_recovery": {
            "group_id": live_abrupt_rebalance["group_id"],
            "assigned_partitions": live_abrupt_rebalance["assigned_partitions"],
            "topic_partition_count": live_abrupt_rebalance["topic_partition_count"],
            "probe_consumed_uncommitted_event": live_abrupt_rebalance["probe_consumed_event_id"],
            "probe_commits_attempted": live_abrupt_rebalance["probe_commits_attempted"],
            "probe_killed_ungracefully": live_abrupt_rebalance["probe_killed_ungracefully"],
            "expected_event_count": len(live_abrupt_ids),
            "all_records_persisted_once_after_member_loss": True,
            "worker_restart_count_before": live_abrupt_rebalance["worker_restart_count_before"],
            "worker_restart_count_after": live_abrupt_restart_count_after,
            "worker_container_restarted": False,
        },
        "restart_recovery": {
            "services_restarted": list(restarted_services),
            "postgres_event_survived": True,
            "contextual_incident_survived": True,
            "contextual_association_survived": True,
            "contextual_evidence_links_survived": True,
            "validated_evidence_event_ids": sorted(restored_evidence_event_ids),
            "object_sha256_reverified": True,
            "worker_heartbeat_recovered": True,
            "dashboard_http_status": recovered_dashboard_status,
        },
    }


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"demo", "live"}:
        raise SystemExit("usage: python -m eval.verify_compose_runtime demo|live")
    result = verify_demo() if sys.argv[1] == "demo" else verify_live()
    print(json.dumps(result, indent=2, sort_keys=True))
    artifacts = Path("artifacts/compose-runtime")
    artifacts.mkdir(parents=True, exist_ok=True)
    (artifacts / f"{sys.argv[1]}.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
