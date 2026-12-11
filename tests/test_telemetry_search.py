from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from services.soc.main import create_app
from services.soc.store import SQLiteSocStore
from shared.schemas import SecurityTelemetryEvent


def event(
    event_id: str,
    *,
    timestamp: datetime,
    source_name: str = "Windows Security",
    category: str = "authentication",
    severity: int = 8,
    outcome: str = "failure",
    host_name: str = "workstation-01",
    user_name: str = "analyst",
    process_name: str = "powershell.exe",
    message: str = "Logon failure",
) -> SecurityTelemetryEvent:
    return SecurityTelemetryEvent(
        event_id=event_id,
        scenario_id="imported-telemetry",
        timestamp=timestamp,
        source_name=source_name,
        source_format="jsonl",
        canonical_record_sha256=(format(abs(hash(event_id)), "064x")[-64:]),
        category=category,
        severity=severity,
        outcome=outcome,
        host_name=host_name,
        user_name=user_name,
        process_name=process_name,
        message=message,
    )


def populated_store() -> SQLiteSocStore:
    store = SQLiteSocStore()
    records = [
        event(
            "event-1",
            timestamp=datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc),
            host_name="workstation-01",
            message="PowerShell logon failure",
        ),
        event(
            "event-2",
            timestamp=datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc),
            source_name="Linux Auditd",
            category="process",
            severity=5,
            outcome="success",
            host_name="server-02",
            user_name="svc-account",
            process_name="sshd",
            message="SSH session opened",
        ),
        event(
            "event-3",
            timestamp=datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc),
            host_name="workstation-02",
            message="PowerShell suspicious script block",
        ),
    ]
    for item in records:
        store.add_record("security_telemetry", item)
    return store


def test_search_filters_across_fields_and_returns_bounded_pages():
    store = populated_store()
    try:
        first_page, total = store.search_security_telemetry(
            query="powershell",
            category="AUTHENTICATION",
            outcome="failure",
            severity_min=7,
            limit=1,
            offset=0,
        )
        assert total == 2
        assert len(first_page) == 1
        assert first_page[0].event_id == "event-3"

        second_page, total_again = store.search_security_telemetry(
            query="powershell",
            category="authentication",
            outcome="failure",
            severity_min=7,
            limit=1,
            offset=1,
        )
        assert total_again == 2
        assert len(second_page) == 1
        assert second_page[0].event_id == "event-1"
    finally:
        store.close()


def test_search_applies_timezone_aware_time_window_and_severity():
    store = populated_store()
    try:
        records, total = store.search_security_telemetry(
            start_time="2026-12-10T08:30:00+00:00",
            end_time="2026-12-10T10:00:00Z",
            severity_min=4,
            severity_max=6,
            limit=20,
        )
        assert total == 1
        assert records[0].event_id == "event-2"
    finally:
        store.close()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"start_time": "2026-12-10T00:00:00"}, "start_time must include a timezone"),
        ({"start_time": "not-a-time"}, "start_time must be an ISO 8601"),
        ({"start_time": "2026-12-11T00:00:00Z", "end_time": "2026-12-10T00:00:00Z"}, "start_time must not be later"),
        ({"severity_min": 9, "severity_max": 2}, "severity_min must not exceed"),
        ({"limit": 501}, "limit must be between"),
        ({"offset": 100001}, "offset must be between"),
    ],
)
def test_search_rejects_invalid_filters(kwargs, message):
    store = populated_store()
    try:
        with pytest.raises(ValueError, match=message):
            store.search_security_telemetry(**kwargs)
    finally:
        store.close()


def test_search_endpoint_returns_total_and_filter_metadata():
    store = populated_store()
    app = create_app(store=store, read_only=True, seed_demo=False)
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/telemetry/search",
            params={"q": "workstation-02", "limit": 10, "offset": 0},
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["has_more"] is False
    assert payload["items"][0]["record_id"] == "event-3"
    assert payload["items"][0]["details"]["host_name"] == "workstation-02"
    store.close()


def test_legacy_telemetry_events_endpoint_remains_an_array():
    store = populated_store()
    app = create_app(store=store, read_only=True, seed_demo=False)
    with TestClient(app) as client:
        response = client.get("/api/v1/telemetry/events?limit=2")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) == 2
    store.close()
