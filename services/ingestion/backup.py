"""Consistent ingestion-event/outbox SQLite backup, verification and restore CLI."""
from __future__ import annotations

import argparse
import json
import logging
import os
import stat
import sys
import tempfile
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path

from shared.sqlite_security import DatabaseSecurityError, open_database, validate_encryption_key

logger = logging.getLogger(__name__)


REQUIRED_TABLES = {"events", "outbox"}
OPTIONAL_TABLES = {"sigma_rules", "sigma_matches"}


class EventDatabaseBackupError(RuntimeError):
    """The ingestion event/outbox database failed backup or integrity validation."""


@dataclass(frozen=True)
class EventDatabaseReport:
    path: str
    size_bytes: int
    event_count: int
    outbox_count: int
    pending_outbox_count: int
    sigma_rule_count: int
    sigma_match_count: int
    integrity: str


def _database_path(value: str | Path) -> Path:
    raw = str(value).strip()
    if not raw or raw == ":memory:":
        raise EventDatabaseBackupError("a file-backed ingestion SQLite database path is required")
    return Path(raw).expanduser().resolve()


def _connect_readonly(
    path: Path, encryption_key: str | None = None
) -> sqlite3.Connection:
    if not path.is_file():
        raise EventDatabaseBackupError("ingestion database file does not exist")
    try:
        connection = open_database(
            path, encryption_key=encryption_key, read_only=True, timeout=10.0
        )
        connection.execute("PRAGMA busy_timeout=10000")
        return connection
    except Exception as exc:
        raise EventDatabaseBackupError(
            "could not open ingestion database read-only; check the path and encryption key"
        ) from exc


def _inspect_connection(
    connection: sqlite3.Connection, path: Path
) -> EventDatabaseReport:
    try:
        integrity_rows = [
            str(row[0]) for row in connection.execute("PRAGMA integrity_check")
        ]
        if integrity_rows != ["ok"]:
            raise EventDatabaseBackupError(
                "ingestion database integrity_check did not return exactly 'ok'"
            )
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise EventDatabaseBackupError(
                "ingestion database foreign_key_check found violations"
            )
        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise EventDatabaseBackupError(
                "ingestion database is missing required tables: "
                + ", ".join(sorted(missing))
            )

        def count(table: str, *, where: str = "") -> int:
            if table not in tables:
                return 0
            return int(
                connection.execute(
                    f"SELECT COUNT(*) FROM {table} {where}"
                ).fetchone()[0]
            )

        return EventDatabaseReport(
            path=str(path),
            size_bytes=path.stat().st_size if path.exists() else 0,
            event_count=count("events"),
            outbox_count=count("outbox"),
            pending_outbox_count=count("outbox", where="WHERE published_at IS NULL"),
            sigma_rule_count=count("sigma_rules"),
            sigma_match_count=count("sigma_matches"),
            integrity="ok",
        )
    except EventDatabaseBackupError:
        raise
    except Exception as exc:
        raise EventDatabaseBackupError(
            "ingestion database integrity inspection failed"
        ) from exc


def verify_database(
    database_path: str | Path, *, encryption_key: str | None = None
) -> EventDatabaseReport:
    """Verify a file-backed ingestion database without changing it."""
    path = _database_path(database_path)
    connection = _connect_readonly(path, encryption_key)
    try:
        return _inspect_connection(connection, path)
    finally:
        connection.close()


def _sync_parent_directory(path: Path) -> None:
    descriptor: int | None = None
    try:
        descriptor = os.open(path.parent, os.O_RDONLY)
        os.fsync(descriptor)
    except OSError as sync_exc:
        logger.warning("ingestion backup directory durability sync could not be confirmed (%s)", type(sync_exc).__name__)
    finally:
        if descriptor is not None:
            os.close(descriptor)


def backup_database(
    source_path: str | Path,
    destination_path: str | Path,
    *,
    overwrite: bool = False,
    encryption_key: str | None = None,
) -> EventDatabaseReport:
    """Create an online consistent snapshot and publish it only after validation."""
    key = validate_encryption_key(encryption_key)
    source = _database_path(source_path)
    destination = _database_path(destination_path)
    if source == destination:
        raise EventDatabaseBackupError(
            "backup destination must differ from the live event database"
        )
    if destination.exists() and not overwrite:
        raise FileExistsError(f"backup destination already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_connection = _connect_readonly(source, key)
    temporary_path: Path | None = None
    target_connection: sqlite3.Connection | None = None
    try:
        _inspect_connection(source_connection, source)
        with tempfile.NamedTemporaryFile(
            prefix="." + destination.name + ".",
            suffix=".tmp",
            dir=destination.parent,
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)

        target_connection = open_database(
            temporary_path, encryption_key=key, timeout=10.0
        )
        source_connection.backup(target_connection, pages=256, sleep=0.05)
        report = _inspect_connection(target_connection, temporary_path)
        target_connection.close()
        target_connection = None

        if key is not None:
            with temporary_path.open("rb") as handle:
                if handle.read(16).startswith(b"SQLite format 3"):
                    raise EventDatabaseBackupError(
                        "encrypted backup retained a plaintext SQLite header"
                    )

        try:
            os.chmod(temporary_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("ingestion temporary backup permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        descriptor = os.open(temporary_path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

        if overwrite:
            os.replace(temporary_path, destination)
        else:
            # A hard-link publication is atomic and refuses a destination that
            # appeared after the initial existence check.
            try:
                os.link(temporary_path, destination)
            except FileExistsError:
                raise
            temporary_path.unlink()
        temporary_path = None
        try:
            os.chmod(destination, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("published ingestion backup permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        _sync_parent_directory(destination)

        return EventDatabaseReport(
            path=str(destination),
            size_bytes=destination.stat().st_size,
            event_count=report.event_count,
            outbox_count=report.outbox_count,
            pending_outbox_count=report.pending_outbox_count,
            sigma_rule_count=report.sigma_rule_count,
            sigma_match_count=report.sigma_match_count,
            integrity="ok",
        )
    except (EventDatabaseBackupError, FileExistsError):
        raise
    except Exception as exc:
        raise EventDatabaseBackupError(
            "ingestion online backup failed; destination was not published"
        ) from exc
    finally:
        source_connection.close()
        if target_connection is not None:
            target_connection.close()
        if temporary_path is not None:
            for candidate in (
                temporary_path,
                Path(str(temporary_path) + "-wal"),
                Path(str(temporary_path) + "-shm"),
            ):
                try:
                    candidate.unlink()
                except FileNotFoundError:
                    logger.debug("temporary ingestion SQLite sidecar already absent: %s", candidate.name)
                except OSError as cleanup_exc:
                    logger.warning("could not remove temporary ingestion SQLite sidecar %s (%s)", candidate.name, type(cleanup_exc).__name__)


def restore_database(
    backup_path: str | Path,
    destination_path: str | Path,
    *,
    overwrite: bool = False,
    encryption_key: str | None = None,
) -> EventDatabaseReport:
    """Restore a verified event/outbox backup into a new database path."""
    return backup_database(
        backup_path,
        destination_path,
        overwrite=overwrite,
        encryption_key=encryption_key,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Backup, verify, or restore a Chain2Wire ingestion event/outbox database."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    backup = commands.add_parser("backup", help="create a consistent online backup")
    backup.add_argument("source")
    backup.add_argument("destination")
    backup.add_argument("--overwrite", action="store_true")

    verify = commands.add_parser("verify", help="run SQLite integrity and schema checks")
    verify.add_argument("database")

    restore = commands.add_parser("restore", help="restore a verified backup to a new path")
    restore.add_argument("source")
    restore.add_argument("destination")
    restore.add_argument("--overwrite", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        key = os.getenv("EVENT_DATABASE_ENCRYPTION_KEY")
        if args.command == "backup":
            report = backup_database(
                args.source,
                args.destination,
                overwrite=args.overwrite,
                encryption_key=key,
            )
        elif args.command == "restore":
            report = restore_database(
                args.source,
                args.destination,
                overwrite=args.overwrite,
                encryption_key=key,
            )
        else:
            report = verify_database(args.database, encryption_key=key)
        print(json.dumps(asdict(report), sort_keys=True))
        return 0
    except (EventDatabaseBackupError, DatabaseSecurityError, FileExistsError, OSError) as exc:
        print(
            json.dumps({
                "status": "error",
                "error_type": type(exc).__name__,
                "detail": str(exc),
            }),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
