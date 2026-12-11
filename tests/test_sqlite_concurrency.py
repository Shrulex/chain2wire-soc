from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier

from services.ingestion.storage import EventConflictError, EventStore
from services.soc.store import RecordConflictError, SQLiteSocStore
from shared.schemas import CodeSliceAlert, PullRequestEvent

FIXED_TIME = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)
CONCURRENT_WRITERS = 12


def _open_event_stores(path: Path, count: int) -> list[EventStore]:
    # Initialise the schema before opening the independent writer connections.
    initial = EventStore(path)
    initial.close()
    return [EventStore(path) for _ in range(count)]


def _open_soc_stores(path: Path, count: int) -> list[SQLiteSocStore]:
    initial = SQLiteSocStore(path)
    initial.close()
    return [SQLiteSocStore(path) for _ in range(count)]


def _pull_request_event(*, event_id: str, pr_number: int = 7) -> PullRequestEvent:
    return PullRequestEvent(
        event_id=event_id,
        scenario_id="multi-connection-race",
        timestamp=FIXED_TIME,
        pr_id="race-pr-7",
        repository="owner/repo",
        pr_number=pr_number,
        action="opened",
        head_sha="a" * 40,
        base_sha="b" * 40,
    )


def _code_record(*, record_id: str, score: float) -> CodeSliceAlert:
    return CodeSliceAlert(
        event_id=record_id,
        scenario_id="multi-connection-race",
        timestamp=FIXED_TIME,
        source="npm_pkg",
        repository="owner/repo",
        file_path="package/index.js",
        language="javascript",
        sink_symbol="exec",
        gnn_score=score,
        sliced_code="exec(untrusted_input)",
    )


def test_ingestion_outbox_duplicate_replay_is_atomic_across_connections(tmp_path):
    database = tmp_path / "events.sqlite3"
    stores = _open_event_stores(database, CONCURRENT_WRITERS)
    barrier = Barrier(CONCURRENT_WRITERS)
    event = _pull_request_event(event_id="event-race-identical")

    def insert(store: EventStore) -> str:
        try:
            barrier.wait(timeout=10)
            return "duplicate" if store.add_event(event) else "inserted"
        finally:
            store.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_WRITERS) as pool:
        outcomes = list(pool.map(insert, stores))

    assert outcomes.count("inserted") == 1
    assert outcomes.count("duplicate") == CONCURRENT_WRITERS - 1

    reader = EventStore(database)
    try:
        assert reader.get_event(event.event_id)["event_id"] == event.event_id
        assert reader.pending_count() == 1
        assert len(reader.pending_events(limit=100)) == 1
    finally:
        reader.close()


def test_ingestion_outbox_conflicting_replay_returns_conflict_not_sqlite_error(tmp_path):
    database = tmp_path / "events-conflict.sqlite3"
    stores = _open_event_stores(database, CONCURRENT_WRITERS)
    barrier = Barrier(CONCURRENT_WRITERS)
    events = [
        _pull_request_event(event_id="event-race-conflict", pr_number=index + 1)
        for index in range(CONCURRENT_WRITERS)
    ]

    def insert(pair: tuple[EventStore, PullRequestEvent]) -> str:
        store, event = pair
        try:
            barrier.wait(timeout=10)
            try:
                return "duplicate" if store.add_event(event) else "inserted"
            except EventConflictError:
                return "conflict"
        finally:
            store.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_WRITERS) as pool:
        outcomes = list(pool.map(insert, zip(stores, events)))

    assert outcomes.count("inserted") == 1
    assert outcomes.count("conflict") == CONCURRENT_WRITERS - 1

    reader = EventStore(database)
    try:
        assert reader.pending_count() == 1
        assert len(reader.pending_events(limit=100)) == 1
    finally:
        reader.close()


def test_soc_record_duplicate_replay_is_atomic_across_connections(tmp_path):
    database = tmp_path / "soc.sqlite3"
    stores = _open_soc_stores(database, CONCURRENT_WRITERS)
    barrier = Barrier(CONCURRENT_WRITERS)
    record = _code_record(record_id="soc-race-identical", score=0.2)

    def insert(store: SQLiteSocStore) -> bool:
        try:
            barrier.wait(timeout=10)
            return store.add_record("code_alert", record)
        finally:
            store.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_WRITERS) as pool:
        outcomes = list(pool.map(insert, stores))

    assert outcomes.count(True) == 1
    assert outcomes.count(False) == CONCURRENT_WRITERS - 1

    reader = SQLiteSocStore(database)
    try:
        records = reader.records_for_scenario("multi-connection-race")
        assert len(records) == 1
        assert records[0].event_id == record.event_id
    finally:
        reader.close()


def test_soc_conflicting_replay_returns_record_conflict_not_sqlite_error(tmp_path):
    database = tmp_path / "soc-conflict.sqlite3"
    stores = _open_soc_stores(database, CONCURRENT_WRITERS)
    barrier = Barrier(CONCURRENT_WRITERS)
    records = [
        _code_record(record_id="soc-race-conflict", score=(index + 1) / 20)
        for index in range(CONCURRENT_WRITERS)
    ]

    def insert(pair: tuple[SQLiteSocStore, CodeSliceAlert]) -> str:
        store, record = pair
        try:
            barrier.wait(timeout=10)
            try:
                return "inserted" if store.add_record("code_alert", record) else "duplicate"
            except RecordConflictError:
                return "conflict"
        finally:
            store.close()

    with ThreadPoolExecutor(max_workers=CONCURRENT_WRITERS) as pool:
        outcomes = list(pool.map(insert, zip(stores, records)))

    assert outcomes.count("inserted") == 1
    assert outcomes.count("conflict") == CONCURRENT_WRITERS - 1

    reader = SQLiteSocStore(database)
    try:
        persisted = reader.records_for_scenario("multi-connection-race")
        assert len(persisted) == 1
        assert persisted[0].event_id == "soc-race-conflict"
    finally:
        reader.close()
