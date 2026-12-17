"""Consistent SQLite backup, integrity verification, and safe restore CLI."""
from __future__ import annotations

import argparse
import json
import logging
import os
import sqlite3
import stat
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from shared.sqlite_security import DatabaseSecurityError, open_database, validate_encryption_key
from shared.sqlite_migration import copy_sqlite_database

logger = logging.getLogger(__name__)


REQUIRED_TABLES = {"records", "incidents", "decisions"}


class DatabaseBackupError(RuntimeError):
    """The source or backup does not satisfy the SOC SQLite contract."""


@dataclass(frozen=True)
class DatabaseReport:
    path: str
    size_bytes: int
    record_count: int
    incident_count: int
    decision_count: int
    integrity: str


def _database_path(value: str | Path) -> Path:
    raw = str(value).strip()
    if not raw or raw == ":memory:":
        raise DatabaseBackupError("a file-backed SOC SQLite database path is required")
    return Path(raw).expanduser().resolve()


def _connect_readonly(
    path: Path, encryption_key: str | None = None
) -> sqlite3.Connection:
    if not path.is_file():
        raise DatabaseBackupError(f"database file does not exist: {path}")
    try:
        connection = open_database(
            path, encryption_key=encryption_key, read_only=True, timeout=10.0
        )
        connection.execute("PRAGMA busy_timeout=10000")
        return connection
    except Exception as exc:
        raise DatabaseBackupError("could not open database read-only") from exc


def _inspect_connection(connection: sqlite3.Connection, path: Path) -> DatabaseReport:
    try:
        integrity_rows = [str(row[0]) for row in connection.execute("PRAGMA integrity_check")]
        if integrity_rows != ["ok"]:
            raise DatabaseBackupError("SQLite integrity_check did not return exactly 'ok'")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise DatabaseBackupError("SQLite foreign_key_check found violations")
        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise DatabaseBackupError(
                "database is missing required SOC tables: " + ", ".join(sorted(missing))
            )
        counts = {
            table: int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in ("records", "incidents", "decisions")
        }
        return DatabaseReport(
            path=str(path),
            size_bytes=path.stat().st_size if path.exists() else 0,
            record_count=counts["records"],
            incident_count=counts["incidents"],
            decision_count=counts["decisions"],
            integrity="ok",
        )
    except DatabaseBackupError:
        raise
    except Exception as exc:
        raise DatabaseBackupError("database integrity inspection failed") from exc


def verify_database(
    database_path: str | Path, *, encryption_key: str | None = None
) -> DatabaseReport:
    """Verify a file-backed SOC database without changing it."""
    path = _database_path(database_path)
    connection = _connect_readonly(path, encryption_key)
    try:
        return _inspect_connection(connection, path)
    finally:
        connection.close()


def backup_database(
    source_path: str | Path,
    destination_path: str | Path,
    *,
    overwrite: bool = False,
    encryption_key: str | None = None,
) -> DatabaseReport:
    """Take an online consistent backup and atomically publish the verified file."""
    source = _database_path(source_path)
    destination = Path(destination_path).expanduser().resolve()
    if source == destination:
        raise DatabaseBackupError("backup destination must differ from the live database")
    if destination.exists() and not overwrite:
        raise FileExistsError(f"backup destination already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_connection = _connect_readonly(source, encryption_key)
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
            temporary_path, encryption_key=encryption_key, timeout=10.0
        )
        source_connection.backup(target_connection, pages=256, sleep=0.05)
        report = _inspect_connection(target_connection, temporary_path)
        target_connection.close()
        target_connection = None

        try:
            os.chmod(temporary_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("backup file permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        descriptor = os.open(temporary_path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(temporary_path, destination)
        temporary_path = None

        try:
            os.chmod(destination, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("published backup permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        directory_fd: int | None = None
        try:
            directory_fd = os.open(destination.parent, os.O_RDONLY)
            os.fsync(directory_fd)
        except OSError as sync_exc:
            logger.warning("backup directory durability sync could not be confirmed (%s)", type(sync_exc).__name__)
        finally:
            if directory_fd is not None:
                os.close(directory_fd)

        return DatabaseReport(
            path=str(destination),
            size_bytes=destination.stat().st_size,
            record_count=report.record_count,
            incident_count=report.incident_count,
            decision_count=report.decision_count,
            integrity="ok",
        )
    except Exception as exc:
        if isinstance(exc, DatabaseBackupError):
            raise
        raise DatabaseBackupError(
            "database online backup failed; destination was not published"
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
                    logger.debug("temporary SQLite sidecar already absent: %s", candidate.name)
                except OSError as cleanup_exc:
                    logger.warning("could not remove temporary SQLite sidecar %s (%s)", candidate.name, type(cleanup_exc).__name__)


def encrypt_database(
    source_path: str | Path,
    destination_path: str | Path,
    encryption_key: str,
) -> DatabaseReport:
    """Create a new SQLCipher copy from a plaintext SOC database; never overwrite source."""
    key = validate_encryption_key(encryption_key)
    if key is None:
        raise DatabaseBackupError("a 256-bit SQLCipher encryption key is required")
    source = _database_path(source_path)
    destination = Path(destination_path).expanduser().resolve()
    if source == destination:
        raise DatabaseBackupError("encrypted destination must differ from the plaintext source")
    if destination.exists():
        raise FileExistsError(f"encrypted destination already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    source_connection = _connect_readonly(source)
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
            temporary_path, encryption_key=key, require_encryption=True, timeout=10.0
        )
        # One-time plaintext -> SQLCipher migration, streamed from the source.
        copy_sqlite_database(source_connection, target_connection)
        report = _inspect_connection(target_connection, temporary_path)
        target_connection.close()
        target_connection = None

        with temporary_path.open("rb") as handle:
            if handle.read(16).startswith(b"SQLite format 3"):
                raise DatabaseBackupError("encrypted output retained a plaintext SQLite header")
        try:
            os.chmod(temporary_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("encrypted temporary database permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        descriptor = os.open(temporary_path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(temporary_path, destination)
        temporary_path = None
        try:
            os.chmod(destination, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as permission_exc:
            logger.warning("encrypted database permission hardening could not be reapplied (%s)", type(permission_exc).__name__)
        return verify_database(destination, encryption_key=key)
    except DatabaseBackupError:
        raise
    except Exception as exc:
        raise DatabaseBackupError(
            "database encryption migration failed; plaintext source was not modified"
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
                    logger.debug("temporary SQLite sidecar already absent: %s", candidate.name)
                except OSError as cleanup_exc:
                    logger.warning("could not remove temporary SQLite sidecar %s (%s)", candidate.name, type(cleanup_exc).__name__)


def restore_database(
    backup_path: str | Path,
    destination_path: str | Path,
    *,
    overwrite: bool = False,
    encryption_key: str | None = None,
) -> DatabaseReport:
    """Restore only a verified backup; preserve the destination until atomic publish."""
    return backup_database(
        backup_path, destination_path, overwrite=overwrite,
        encryption_key=encryption_key,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create, verify, or restore a Chain2Wire-SOC SQLite database snapshot."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup", help="create a consistent online backup")
    backup.add_argument("source")
    backup.add_argument("destination")
    backup.add_argument("--overwrite", action="store_true")
    verify = commands.add_parser("verify", help="run SQLite and SOC schema integrity checks")
    verify.add_argument("database")
    encrypt = commands.add_parser("encrypt", help="create an encrypted SQLCipher copy; source is preserved")
    encrypt.add_argument("source")
    encrypt.add_argument("destination")
    restore = commands.add_parser("restore", help="restore a verified backup to a new database path")
    restore.add_argument("source")
    restore.add_argument("destination")
    restore.add_argument("--overwrite", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        encryption_key = os.getenv("SOC_DATABASE_ENCRYPTION_KEY")
        if args.command == "backup":
            report = backup_database(
                args.source, args.destination, overwrite=args.overwrite,
                encryption_key=encryption_key,
            )
        elif args.command == "restore":
            report = restore_database(
                args.source, args.destination, overwrite=args.overwrite,
                encryption_key=encryption_key,
            )
        elif args.command == "encrypt":
            if not encryption_key:
                raise DatabaseBackupError(
                    "set SOC_DATABASE_ENCRYPTION_KEY to a 64-character hexadecimal key before migration"
                )
            report = encrypt_database(args.source, args.destination, encryption_key)
        else:
            report = verify_database(args.database, encryption_key=encryption_key)
        print(json.dumps(asdict(report), sort_keys=True))
        return 0
    except (DatabaseBackupError, FileExistsError, OSError) as exc:
        print(
            json.dumps({"status": "error", "error_type": type(exc).__name__, "detail": str(exc)}),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
