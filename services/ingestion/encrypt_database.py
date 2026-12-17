"""Safe one-way migration from a plaintext event store to SQLCipher."""
from __future__ import annotations

import argparse
import json
import logging
import os
import sqlite3
import stat
import sys
import tempfile
from pathlib import Path

from shared.sqlite_security import DatabaseSecurityError, open_database, validate_encryption_key
from shared.sqlite_migration import copy_sqlite_database

logger = logging.getLogger(__name__)


REQUIRED_TABLES = {"events", "outbox"}


def encrypt_event_database(
    source_path: str | Path, destination_path: str | Path, encryption_key: str
) -> dict[str, int | str]:
    key = validate_encryption_key(encryption_key)
    if key is None:
        raise DatabaseSecurityError("a 256-bit SQLCipher encryption key is required")
    source = Path(source_path).expanduser().resolve()
    destination = Path(destination_path).expanduser().resolve()
    if source == destination:
        raise ValueError("encrypted destination must differ from plaintext source")
    if not source.is_file():
        raise FileNotFoundError(source)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_connection = sqlite3.connect(
        source.as_uri() + "?mode=ro", uri=True, timeout=10.0
    )
    target_connection = None
    temporary_path: Path | None = None
    try:
        integrity = [str(row[0]) for row in source_connection.execute("PRAGMA integrity_check")]
        if integrity != ["ok"]:
            raise ValueError("source event database failed integrity_check")
        if source_connection.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("source event database has foreign-key violations")
        tables = {
            str(row[0]) for row in source_connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise ValueError("source event database is missing tables: " + ", ".join(sorted(missing)))

        with tempfile.NamedTemporaryFile(
            prefix="." + destination.name + ".", suffix=".tmp",
            dir=destination.parent, delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
        target_connection = open_database(
            temporary_path, encryption_key=key, require_encryption=True, timeout=10.0
        )
        # One-time plaintext -> SQLCipher migration, streamed from the source.
        copy_sqlite_database(source_connection, target_connection)
        integrity = [str(row[0]) for row in target_connection.execute("PRAGMA integrity_check")]
        if integrity != ["ok"]:
            raise ValueError("encrypted destination failed integrity_check")
        if target_connection.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("encrypted destination has foreign-key violations")
        event_count = int(target_connection.execute("SELECT COUNT(*) FROM events").fetchone()[0])
        outbox_count = int(target_connection.execute("SELECT COUNT(*) FROM outbox").fetchone()[0])
        target_connection.close()
        target_connection = None

        with temporary_path.open("rb") as handle:
            if handle.read(16).startswith(b"SQLite format 3"):
                raise ValueError("encrypted output retained a plaintext SQLite header")
        try:
            os.chmod(temporary_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("encrypted migration temporary-file permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        with temporary_path.open("rb") as handle:
            os.fsync(handle.fileno())
        os.replace(temporary_path, destination)
        temporary_path = None
        try:
            os.chmod(destination, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("encrypted migration destination permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        return {
            "path": str(destination),
            "event_count": event_count,
            "outbox_count": outbox_count,
            "size_bytes": destination.stat().st_size,
            "integrity": "ok",
        }
    finally:
        source_connection.close()
        if target_connection is not None:
            target_connection.close()
        if temporary_path is not None:
            for candidate in (
                temporary_path, Path(str(temporary_path) + "-wal"),
                Path(str(temporary_path) + "-shm"),
            ):
                try:
                    candidate.unlink()
                except FileNotFoundError:
                    logger.debug("temporary ingestion SQLite sidecar already absent: %s", candidate.name)
                except OSError as cleanup_exc:
                    logger.warning("could not remove temporary ingestion SQLite sidecar %s (%s)", candidate.name, type(cleanup_exc).__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Migrate a plaintext Chain2Wire ingestion event database to SQLCipher."
    )
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args(argv)
    key = os.getenv("EVENT_DATABASE_ENCRYPTION_KEY")
    try:
        if not key:
            raise DatabaseSecurityError(
                "set EVENT_DATABASE_ENCRYPTION_KEY to a 64-character hexadecimal key"
            )
        print(json.dumps(
            encrypt_event_database(args.source, args.destination, key), sort_keys=True
        ))
        return 0
    except (DatabaseSecurityError, sqlite3.Error, ValueError, FileExistsError, FileNotFoundError, OSError) as exc:
        print(json.dumps({
            "status": "error", "error_type": type(exc).__name__, "detail": str(exc)
        }), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
