"""Streaming SQLite dump transfer for cross-driver database migration."""
from __future__ import annotations

from typing import Any


def copy_sqlite_database(source_connection: Any, target_connection: Any) -> None:
    """Stream schema and rows from a stdlib SQLite connection into a keyed target.

    This is deliberately for one-time migrations while the source service is
    stopped. Routine backups should use the same driver's online backup API.
    """
    user_version = int(source_connection.execute("PRAGMA user_version").fetchone()[0])
    application_id = int(source_connection.execute("PRAGMA application_id").fetchone()[0])
    try:
        for statement in source_connection.iterdump():
            if statement.strip():
                target_connection.execute(statement)
        target_connection.commit()
        target_connection.execute(f"PRAGMA user_version = {user_version}")
        target_connection.execute(f"PRAGMA application_id = {application_id}")
        target_connection.commit()
    except Exception:
        target_connection.rollback()
        raise
