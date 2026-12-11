from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from services.ingestion.storage import EventStore
from services.ingestion.encrypt_database import encrypt_event_database
from services.soc.backup import (
    DatabaseBackupError,
    backup_database,
    encrypt_database,
    restore_database,
    verify_database,
)
from services.soc.models import parse_soc_record
from services.soc.store import SQLiteSocStore
from shared.schemas import PullRequestEvent
from shared.sqlite_security import DatabaseSecurityError, open_database


EVENT_KEY = "0" * 64
SOC_KEY = "1" * 64
WRONG_KEY = "2" * 64


def _soc_payload() -> dict:
    return {
        "event_id": "encrypted-record-1",
        "scenario_id": "encrypted-scenario",
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "src/job.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.8,
        "sliced_code": "exec(userInput)",
    }


def _pr_event() -> PullRequestEvent:
    return PullRequestEvent(
        event_id="encrypted-event-1",
        scenario_id="encrypted-event-scenario",
        pr_id="owner/repo#17",
        repository="owner/repo",
        pr_number=17,
        action="opened",
        head_sha="a" * 40,
        base_sha="b" * 40,
    )


def _assert_not_plaintext_sqlite(path: Path) -> None:
    assert path.read_bytes()[:16] != b"SQLite format 3\x00"


def test_soc_store_encrypts_database_and_reopens_with_correct_key(tmp_path: Path):
    path = tmp_path / "soc-encrypted.sqlite3"
    store = SQLiteSocStore(path, encryption_key=SOC_KEY, require_encryption=True)
    payload = _soc_payload()
    record = parse_soc_record("code_alert", payload)
    assert store.add_record("code_alert", record, idempotency_payload=payload)
    store.close()

    _assert_not_plaintext_sqlite(path)
    with pytest.raises(sqlite3.DatabaseError):
        plain = sqlite3.connect(path)
        try:
            plain.execute("SELECT name FROM sqlite_master").fetchall()
        finally:
            plain.close()

    reopened = SQLiteSocStore(path, encryption_key=SOC_KEY, require_encryption=True)
    try:
        records = reopened.records_by_type("code_alert")
        assert len(records) == 1
        assert records[0].event_id == "encrypted-record-1"
    finally:
        reopened.close()


def test_event_store_encrypts_durable_events_and_outbox(tmp_path: Path):
    path = tmp_path / "events-encrypted.sqlite3"
    store = EventStore(path, encryption_key=EVENT_KEY, require_encryption=True)
    event = _pr_event()
    assert store.add_event(event) is False
    assert store.add_event(event) is True
    assert store.get_event(event.event_id)["event_id"] == event.event_id
    store.close()

    _assert_not_plaintext_sqlite(path)
    reopened = EventStore(path, encryption_key=EVENT_KEY, require_encryption=True)
    try:
        assert reopened.get_event(event.event_id)["event_id"] == event.event_id
        assert reopened.pending_count() == 1
    finally:
        reopened.close()


def test_encrypted_store_fails_closed_for_missing_or_wrong_keys(tmp_path: Path):
    with pytest.raises(DatabaseSecurityError, match="encryption is required"):
        open_database(tmp_path / "required.sqlite3", require_encryption=True)

    path = tmp_path / "protected.sqlite3"
    store = SQLiteSocStore(path, encryption_key=SOC_KEY, require_encryption=True)
    store.close()
    with pytest.raises(DatabaseSecurityError, match="could not decrypt"):
        SQLiteSocStore(path, encryption_key=WRONG_KEY, require_encryption=True)


def test_plaintext_soc_database_can_be_migrated_without_overwriting_source(tmp_path: Path):
    source = tmp_path / "soc-plaintext.sqlite3"
    encrypted = tmp_path / "soc-encrypted.sqlite3"
    store = SQLiteSocStore(source)
    payload = _soc_payload()
    store.add_record("code_alert", parse_soc_record("code_alert", payload), idempotency_payload=payload)
    store.close()

    report = encrypt_database(source, encrypted, SOC_KEY)
    assert report.integrity == "ok"
    assert report.record_count == 1
    assert source.read_bytes()[:16].startswith(b"SQLite format 3")
    _assert_not_plaintext_sqlite(encrypted)
    assert verify_database(encrypted, encryption_key=SOC_KEY).record_count == 1
    with pytest.raises(DatabaseBackupError):
        verify_database(encrypted)
    with pytest.raises(DatabaseSecurityError):
        open_database(encrypted, encryption_key=WRONG_KEY, read_only=True)


def test_plaintext_event_store_can_be_migrated_without_overwriting_source(tmp_path: Path):
    source = tmp_path / "events-plaintext.sqlite3"
    encrypted = tmp_path / "events-encrypted.sqlite3"
    store = EventStore(source)
    event = _pr_event()
    store.add_event(event)
    store.close()

    report = encrypt_event_database(source, encrypted, EVENT_KEY)
    assert report["integrity"] == "ok"
    assert report["event_count"] == 1
    assert source.read_bytes()[:16].startswith(b"SQLite format 3")
    _assert_not_plaintext_sqlite(encrypted)

    reopened = EventStore(encrypted, encryption_key=EVENT_KEY, require_encryption=True)
    try:
        assert reopened.get_event(event.event_id)["event_id"] == event.event_id
    finally:
        reopened.close()


def test_encrypted_backup_restore_keeps_ciphertext_and_records(tmp_path: Path):
    source = tmp_path / "soc.sqlite3"
    backup = tmp_path / "backups" / "soc.snapshot"
    restored = tmp_path / "restored.sqlite3"
    store = SQLiteSocStore(source, encryption_key=SOC_KEY, require_encryption=True)
    payload = _soc_payload()
    store.add_record("code_alert", parse_soc_record("code_alert", payload), idempotency_payload=payload)

    backup_report = backup_database(source, backup, encryption_key=SOC_KEY)
    assert backup_report.integrity == "ok"
    _assert_not_plaintext_sqlite(backup)
    assert verify_database(backup, encryption_key=SOC_KEY).record_count == 1

    restore_report = restore_database(backup, restored, encryption_key=SOC_KEY)
    assert restore_report.integrity == "ok"
    _assert_not_plaintext_sqlite(restored)
    restored_store = SQLiteSocStore(restored, encryption_key=SOC_KEY, require_encryption=True)
    try:
        assert restored_store.records_by_type("code_alert")[0].event_id == "encrypted-record-1"
    finally:
        restored_store.close()
        store.close()


def test_encryption_migration_rejects_bad_keys_and_does_not_overwrite(tmp_path: Path):
    source = tmp_path / "plain.sqlite3"
    dest = tmp_path / "cipher.sqlite3"
    store = SQLiteSocStore(source)
    store.close()

    with pytest.raises(DatabaseSecurityError, match="64 hexadecimal"):
        encrypt_database(source, dest, "not-a-key")
    assert not dest.exists()
    encrypt_database(source, dest, SOC_KEY)
    with pytest.raises(FileExistsError):
        encrypt_database(source, dest, SOC_KEY)
