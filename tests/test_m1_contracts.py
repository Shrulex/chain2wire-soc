from datetime import datetime, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

from shared.schemas import (
    BuildScenarioEvent,
    IngestionEvent,
    PullRequestEvent,
    ZeekConnectionEvent,
)


def test_supported_ingestion_event_types_validate():
    adapter = TypeAdapter(IngestionEvent)
    pr = {
        "event_type": "pull_request",
        "scenario_id": "scenario-1",
        "pr_id": "pr-1",
        "repository": "owner/repo",
        "pr_number": 1,
        "action": "opened",
        "head_sha": "a" * 40,
        "base_sha": "b" * 40,
    }
    build = {
        "event_type": "build_scenario",
        "scenario_id": "scenario-1",
        "repository": "owner/repo",
        "commit_sha": "a" * 40,
        "build_id": "build-1",
        "container_id": "container-1",
        "package_manager": "npm",
        "scenario_kind": "benign",
    }
    flow = {
        "event_type": "zeek_connection",
        "scenario_id": "scenario-1",
        "zeek_uid": "C2W001",
        "src_ip": "192.0.2.10",
        "src_port": 51000,
        "dst_ip": "198.51.100.10",
        "dst_port": 443,
        "transport_protocol": "quic",
        "application_protocol": "http3",
    }

    assert isinstance(adapter.validate_python(pr), PullRequestEvent)
    assert isinstance(adapter.validate_python(build), BuildScenarioEvent)
    assert isinstance(adapter.validate_python(flow), ZeekConnectionEvent)


def test_unsupported_schema_version_is_rejected():
    with pytest.raises(ValidationError, match="unsupported schema_version"):
        PullRequestEvent(
            schema_version="9.9.9",
            scenario_id="s1",
            pr_id="pr-1",
            repository="owner/repo",
            pr_number=1,
            action="opened",
            head_sha="a" * 40,
            base_sha="b" * 40,
        )


def test_default_event_ids_are_unique():
    base = dict(
        scenario_id="s1",
        pr_id="pr-1",
        repository="owner/repo",
        pr_number=1,
        action="opened",
        head_sha="a" * 40,
        base_sha="b" * 40,
    )
    first = PullRequestEvent(**base)
    second = PullRequestEvent(**base)
    assert first.event_id != second.event_id


def test_transport_and_application_protocols_remain_independent():
    event = ZeekConnectionEvent(
        scenario_id="s1",
        zeek_uid="C2W002",
        src_ip="192.0.2.10",
        src_port=51000,
        dst_ip="198.51.100.10",
        dst_port=443,
        transport_protocol="quic",
        application_protocol="doh",
    )
    assert event.transport_protocol == "quic"
    assert event.application_protocol == "doh"


def test_timezone_naive_timestamp_is_rejected_for_ingestion_event():
    with pytest.raises(ValidationError, match="timezone-aware"):
        PullRequestEvent(
            scenario_id="s1",
            timestamp=datetime(2026, 12, 5),
            pr_id="pr-1",
            repository="owner/repo",
            pr_number=1,
            action="opened",
            head_sha="a" * 40,
            base_sha="b" * 40,
        )
