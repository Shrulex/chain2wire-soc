from __future__ import annotations

import json
import os
import stat
import sqlite3
from pathlib import Path

import pytest

from services.soc.backup import (
    DatabaseBackupError,
    backup_database,
    main,
    restore_database,
    verify_database,
)
from services.soc.models import parse_soc_record
from services.soc.store import SQLiteSocStore


def _record_payload() -> dict:
    return {
        "event_id": "backup-code-event",
        "alert_id": "backup-code-alert",
        "scenario_id": "backup-scenario",
        "commit_sha": "a" * 40,
        "source": "npm_pkg",
        "repository": "owner/repo",
        "file_path": "src/worker.js",
        "language": "javascript",
        "sink_symbol": "child_process.exec",
        "gnn_score": 0.9,
        "sliced_code": "exec(untrustedInput)",
        "evidence_refs": ["code://backup/slice"],
    }


def test_online_backup_and_restore_preserve_soc_records(tmp_path: Path):
    live = tmp_path / "live.sqlite3"
    backup = tmp_path / "backup" / "soc.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    store = SQLiteSocStore(live)
    payload = _record_payload()
    record = parse_soc_record("code_alert", payload)
    assert store.add_record("code_alert", record, idempotency_payload=payload)

    # Keep the live WAL database open to exercise SQLite's online backup API.
    backed_up = backup_database(live, backup)
    assert backed_up.integrity == "ok"
    assert backed_up.record_count == 1
    assert verify_database(backup).record_count == 1

    restored_report = restore_database(backup, restored)
    assert restored_report.integrity == "ok"
    restored_store = SQLiteSocStore(restored)
    try:
        rows = restored_store.records_by_type("code_alert")
        assert len(rows) == 1
        assert rows[0].event_id == "backup-code-event"
    finally:
        restored_store.close()
        store.close()


def test_backup_refuses_overwrite_without_explicit_permission(tmp_path: Path):
    live = tmp_path / "live.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    store = SQLiteSocStore(live)
    store.close()
    backup.write_bytes(b"existing-data")
    with pytest.raises(FileExistsError):
        backup_database(live, backup)

    report = backup_database(live, backup, overwrite=True)
    assert report.integrity == "ok"
    assert verify_database(backup).record_count == 0


def test_verify_rejects_corrupt_or_non_soc_sqlite_files(tmp_path: Path):
    corrupt = tmp_path / "corrupt.sqlite3"
    corrupt.write_bytes(b"not a sqlite database")
    with pytest.raises(DatabaseBackupError):
        verify_database(corrupt)

    unrelated = tmp_path / "unrelated.sqlite3"
    connection = sqlite3.connect(unrelated)
    connection.execute("CREATE TABLE notes(message TEXT)")
    connection.commit()
    connection.close()
    with pytest.raises(DatabaseBackupError, match="missing required SOC tables"):
        verify_database(unrelated)


def test_backup_rejects_memory_database_and_same_source_destination(tmp_path: Path):
    with pytest.raises(DatabaseBackupError, match="file-backed"):
        backup_database(":memory:", tmp_path / "backup.sqlite3")

    live = tmp_path / "live.sqlite3"
    store = SQLiteSocStore(live)
    store.close()
    with pytest.raises(DatabaseBackupError, match="must differ"):
        backup_database(live, live)


def test_backup_permissions_are_restrictive_on_posix(tmp_path: Path):
    if os.name != "posix":
        pytest.skip("POSIX permission bits are not available on this platform")
    live = tmp_path / "live.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    store = SQLiteSocStore(live)
    store.close()
    backup_database(live, backup)
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600


def test_backup_cli_emits_machine_readable_status(tmp_path: Path, capsys):
    live = tmp_path / "live.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    store = SQLiteSocStore(live)
    store.close()

    assert main(["backup", str(live), str(backup)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["integrity"] == "ok"
    assert result["record_count"] == 0

    assert main(["verify", str(backup)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["integrity"] == "ok"
