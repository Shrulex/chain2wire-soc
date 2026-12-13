from __future__ import annotations

import json

from services.ingestion.normalization import normalize_batch


def _one(result):
    assert result.records_seen == 1
    assert len(result.events) == 1
    assert result.errors == []
    return result.events[0]


def test_ecs_json_maps_nested_identity_process_network_and_preserves_safe_unknown_fields():
    record = {
        "@timestamp": "2026-12-13T00:00:00Z",
        "event": {
            "category": ["process"],
            "action": "start",
            "severity": "high",
            "outcome": "success",
        },
        "host": {"name": "ecs-host-1"},
        "user": {"name": "build-user"},
        "process": {
            "name": "node",
            "pid": 321,
            "executable": "/usr/bin/node",
            "command_line": "node service.js",
            "parent": {"pid": 120},
        },
        "source": {"ip": "192.0.2.10", "port": 53000},
        "destination": {"ip": "198.51.100.20", "port": 443},
        "network": {"transport": "TCP", "protocol": "TLS"},
        "container": {"id": "container-ecs-1"},
        "custom_context": {"region": "lab", "password": "must-not-survive"},
        "authorization": "Bearer do-not-store",
    }

    result = normalize_batch(
        json.dumps(record),
        source_name="ecs-event.json",
        scenario_id="ecs-normalization",
    )
    event = _one(result)

    assert result.detected_format == "ecs-json"
    assert event.source_format == "ecs-json"
    assert event.timestamp_quality == "source"
    assert event.category == "process"
    assert event.action == "start"
    assert event.severity == 8
    assert event.host_name == "ecs-host-1"
    assert event.user_name == "build-user"
    assert event.process_name == "node"
    assert event.process_id == 321
    assert event.parent_process_id == 120
    assert str(event.src_ip) == "192.0.2.10"
    assert str(event.dst_ip) == "198.51.100.20"
    assert event.src_port == 53000
    assert event.dst_port == 443
    assert event.protocol == "tcp"
    assert event.container_id == "container-ecs-1"
    assert event.attributes["custom_context"]["region"] == "lab"
    assert "password" not in event.attributes["custom_context"]
    assert "authorization" not in event.attributes


def test_ecs_jsonl_autodetects_by_nested_ecs_envelope():
    record = {
        "@timestamp": "2026-12-13T01:00:00Z",
        "event": {"category": ["network"], "action": "connection"},
        "host": {"name": "ecs-jsonl-sensor"},
        "source": {"ip": "192.0.2.21", "port": 50000},
        "destination": {"ip": "198.51.100.21", "port": 53},
        "network": {"transport": "udp"},
    }

    result = normalize_batch(
        json.dumps(record) + "\n",
        source_name="events.jsonl",
        scenario_id="ecs-jsonl",
    )
    event = _one(result)

    assert result.detected_format == "ecs-json"
    assert event.source_format == "ecs-json"
    assert event.host_name == "ecs-jsonl-sensor"
    assert event.dst_port == 53


def test_suricata_eve_json_maps_alert_signature_severity_and_flow_tuple():
    record = {
        "timestamp": "2026-12-13T02:00:00.000Z",
        "event_type": "alert",
        "src_ip": "203.0.113.10",
        "src_port": 53001,
        "dest_ip": "198.51.100.53",
        "dest_port": 53,
        "proto": "UDP",
        "flow_id": 123456789,
        "alert": {
            "signature": "ET DNS suspicious high entropy query",
            "category": "Potentially Bad Traffic",
            "severity": 1,
        },
        "app_proto": "dns",
        "custom_sensor": "suricata-lab",
    }

    result = normalize_batch(
        json.dumps(record),
        source_name="eve.json",
        scenario_id="suricata-normalization",
    )
    event = _one(result)

    assert result.detected_format == "suricata-eve-json"
    assert event.source_format == "suricata-eve-json"
    assert event.category == "network"
    assert event.action == "ET DNS suspicious high entropy query"
    assert event.message == "ET DNS suspicious high entropy query"
    assert event.severity == 8
    assert event.outcome == "failure"
    assert str(event.src_ip) == "203.0.113.10"
    assert str(event.dst_ip) == "198.51.100.53"
    assert event.dst_port == 53
    assert event.protocol == "udp"
    assert event.attributes["custom_sensor"] == "suricata-lab"


def test_suricata_eve_jsonl_autodetects_and_preserves_multiple_events():
    base = {
        "timestamp": "2026-12-13T03:00:00Z",
        "event_type": "dns",
        "src_ip": "192.0.2.30",
        "dest_ip": "198.51.100.30",
        "proto": "UDP",
        "dns": {"rrname": "example.test"},
    }
    second = {**base, "timestamp": "2026-12-13T03:00:01Z", "event_type": "flow"}

    result = normalize_batch(
        json.dumps(base) + "\n" + json.dumps(second) + "\n",
        source_name="suricata-eve.jsonl",
        scenario_id="suricata-jsonl",
    )

    assert result.detected_format == "suricata-eve-json"
    assert result.records_seen == 2
    assert len(result.events) == 2
    assert [event.category for event in result.events] == ["network", "network"]


def test_ci_webhook_extracts_commit_build_container_and_pull_request_provenance():
    commit = "a" * 40
    image_digest = "sha256:" + "b" * 64
    record = {
        "action": "completed",
        "repository": {"full_name": "org/service"},
        "pull_request": {
            "number": 72,
            "head": {"sha": commit},
        },
        "workflow_run": {
            "id": 99123,
            "name": "release",
            "path": ".github/workflows/release.yml",
            "head_sha": commit,
            "head_branch": "main",
            "updated_at": "2026-12-13T04:00:00Z",
            "conclusion": "failure",
        },
        "deployment": {"payload": {"image_digest": image_digest}},
        "unknown_webhook_extension": {"release_channel": "canary"},
        "token": "must-not-survive",
    }

    result = normalize_batch(
        json.dumps(record),
        source_name="github-workflow.json",
        scenario_id="ci-webhook",
    )
    event = _one(result)

    assert result.detected_format == "ci-webhook-json"
    assert event.source_format == "ci-webhook-json"
    assert event.category == "ci_cd"
    assert event.outcome == "failure"
    assert event.severity == 8
    assert event.commit_sha == commit
    assert event.build_id == "99123"
    assert event.container_id == image_digest
    assert event.pr_id == "org/service#pr-72"
    assert event.attributes["unknown_webhook_extension"]["release_channel"] == "canary"
    assert "token" not in event.attributes


def test_ci_webhook_jsonl_autodetects_and_accepts_push_events():
    commit = "c" * 40
    record = {
        "ref": "refs/heads/main",
        "after": commit,
        "repository": {"full_name": "org/repo"},
        "head_commit": {
            "id": commit,
            "timestamp": "2026-12-13T05:00:00Z",
            "message": "build release",
        },
    }
    result = normalize_batch(
        json.dumps(record) + "\n",
        source_name="github-push.jsonl",
        scenario_id="ci-jsonl",
    )
    event = _one(result)

    assert result.detected_format == "ci-webhook-json"
    assert event.commit_sha == commit
    assert event.category == "ci_cd"
    assert event.action == "refs/heads/main"
    assert event.outcome == "unknown"


def test_explicit_source_adapter_rejects_unsupported_format_names():
    result = normalize_batch(
        '{"event_type":"alert"}',
        file_format="auto",
        scenario_id="unknown-but-accepted",
    )
    assert result.detected_format == "json"
