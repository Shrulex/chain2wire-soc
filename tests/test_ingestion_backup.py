from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from services.ingestion.backup import (
    EventDatabaseBackupError,
    backup_database,
    restore_database,
    verify_database,
)
from services.ingestion.storage import EventStore
from shared.schemas import PullRequestEvent


EVENT_KEY = "a" * 64
WRONG_KEY = "b" * 64


def _event(event_id: str = "backup-event-001") -> PullRequestEvent:
    return PullRequestEvent(
        event_id=event_id,
        scenario_id="backup-scenario",
        pr_id="owner/repo#44",
        repository="owner/repo",
        pr_number=44,
        action="opened",
        head_sha="c" * 40,
        base_sha="d" * 40,
    )


def _assert_ciphertext(path: Path) -> None:
    assert path.read_bytes()[:16] != b"SQLite format 3\x00"


def test_encrypted_event_database_online_backup_and_restore(tmp_path: Path):
    source = tmp_path / "events.sqlite3"
    backup = tmp_path / "backups" / "events.snapshot"
    restored = tmp_path / "restore" / "events.sqlite3"

    # Keep the source store open so the online backup API must include its WAL.
    store = EventStore(source, encryption_key=EVENT_KEY, require_encryption=True)
    event = _event()
    assert store.add_event(event) is False

    backup_report = backup_database(source, backup, encryption_key=EVENT_KEY)
    assert backup_report.integrity == "ok"
    assert backup_report.event_count == 1
    assert backup_report.outbox_count == 1
    assert backup_report.pending_outbox_count == 1
    assert backup_report.sigma_rule_count == 0
    assert backup_report.sigma_match_count == 0
    _assert_ciphertext(backup)

    verified = verify_database(backup, encryption_key=EVENT_KEY)
    assert verified.event_count == 1
    assert verified.pending_outbox_count == 1

    restore_report = restore_database(backup, restored, encryption_key=EVENT_KEY)
    assert restore_report.integrity == "ok"
    _assert_ciphertext(restored)

    restored_store = EventStore(
        restored, encryption_key=EVENT_KEY, require_encryption=True
    )
    try:
        assert restored_store.get_event(event.event_id)["event_id"] == event.event_id
        assert restored_store.pending_count() == 1
    finally:
        restored_store.close()
        store.close()


def test_plaintext_event_database_backup_is_restorable(tmp_path: Path):
    source = tmp_path / "events-plain.sqlite3"
    backup = tmp_path / "events-plain-backup.sqlite3"
    restored = tmp_path / "events-plain-restored.sqlite3"

    store = EventStore(source)
    store.add_event(_event("plaintext-event-001"))
    store.close()

    report = backup_database(source, backup)
    assert report.integrity == "ok"
    assert report.event_count == 1
    assert backup.read_bytes()[:16].startswith(b"SQLite format 3")

    restored_report = restore_database(backup, restored)
    assert restored_report.event_count == 1
    reopened = EventStore(restored)
    try:
        assert reopened.get_event("plaintext-event-001") is not None
    finally:
        reopened.close()


def test_backup_refuses_overwrite_and_preserves_existing_destination(tmp_path: Path):
    source = tmp_path / "events.sqlite3"
    destination = tmp_path / "backup.sqlite3"
    store = EventStore(source)
    store.add_event(_event())
    store.close()
    destination.write_bytes(b"operator-owned existing backup")

    with pytest.raises(FileExistsError):
        backup_database(source, destination)
    assert destination.read_bytes() == b"operator-owned existing backup"

    report = backup_database(source, destination, overwrite=True)
    assert report.integrity == "ok"
    assert report.event_count == 1


def test_wrong_key_and_corrupt_backup_fail_without_publishing_restore(tmp_path: Path):
    source = tmp_path / "events.sqlite3"
    backup = tmp_path / "events.snapshot"
    restore = tmp_path / "should-not-exist.sqlite3"

    store = EventStore(source, encryption_key=EVENT_KEY, require_encryption=True)
    store.add_event(_event())
    store.close()

    with pytest.raises(EventDatabaseBackupError):
        backup_database(source, backup, encryption_key=WRONG_KEY)
    assert not backup.exists()

    report = backup_database(source, backup, encryption_key=EVENT_KEY)
    assert report.integrity == "ok"
    with pytest.raises(EventDatabaseBackupError):
        verify_database(backup, encryption_key=WRONG_KEY)

    backup.write_bytes(b"corrupted snapshot")
    with pytest.raises(EventDatabaseBackupError):
        restore_database(backup, restore, encryption_key=EVENT_KEY)
    assert not restore.exists()


def test_missing_or_in_memory_database_is_rejected(tmp_path: Path):
    with pytest.raises(EventDatabaseBackupError, match="file-backed"):
        backup_database(":memory:", tmp_path / "backup.sqlite3")
    with pytest.raises(EventDatabaseBackupError, match="does not exist"):
        verify_database(tmp_path / "missing.sqlite3")
