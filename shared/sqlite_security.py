"""Shared SQLite/SQLCipher connection policy for local evidence stores.

Encryption keys are raw 256-bit values represented as 64 hexadecimal characters.
The key is supplied out-of-band through environment variables and is never
written to the database or emitted in logs.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any


class DatabaseSecurityError(RuntimeError):
    """Database encryption is unavailable, misconfigured, or cannot be verified."""


_KEY_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def validate_encryption_key(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not _KEY_PATTERN.fullmatch(value):
        raise DatabaseSecurityError(
            "database encryption key must be exactly 64 hexadecimal characters (32 bytes)"
        )
    return value.lower()


def open_database(
    database_path: str | Path,
    *,
    encryption_key: str | None = None,
    require_encryption: bool = False,
    read_only: bool = False,
    timeout: float = 5.0,
    check_same_thread: bool = False,
    isolation_level: str | None = None,
) -> Any:
    """Open SQLite or SQLCipher. Encrypted mode is verified before returning."""
    key = validate_encryption_key(encryption_key)
    if require_encryption and key is None:
        raise DatabaseSecurityError(
            "database encryption is required but no encryption key was configured"
        )

    path = str(database_path)
    if key is None:
        if read_only:
            target = Path(path).expanduser().resolve()
            if not target.is_file():
                raise DatabaseSecurityError(f"database file does not exist: {target}")
            uri = "file:" + target.as_posix() + "?mode=ro"
            connection = sqlite3.connect(
                uri, uri=True, timeout=timeout, check_same_thread=check_same_thread,
                isolation_level=isolation_level,
            )
        else:
            connection = sqlite3.connect(
                path, timeout=timeout, check_same_thread=check_same_thread,
                isolation_level=isolation_level,
            )
        connection.row_factory = sqlite3.Row
        return connection

    try:
        from sqlcipher3 import dbapi2 as sqlcipher
    except ImportError as exc:
        raise DatabaseSecurityError(
            "SQLCipher support is not installed; install the encrypted-storage extra"
        ) from exc

    if read_only:
        target = Path(path).expanduser().resolve()
        if not target.is_file():
            raise DatabaseSecurityError(f"database file does not exist: {target}")
        uri = "file:" + target.as_posix() + "?mode=ro"
        connection = sqlcipher.connect(
            uri, uri=True, timeout=timeout, check_same_thread=check_same_thread,
            isolation_level=isolation_level,
        )
    else:
        connection = sqlcipher.connect(
            path, timeout=timeout, check_same_thread=check_same_thread,
            isolation_level=isolation_level,
        )

    try:
        # Only hexadecimal characters reach this SQL fragment; the key is not
        # interpolated from arbitrary user input.
        connection.execute(f"PRAGMA key = \"x'{key}'\"")
        connection.execute("PRAGMA cipher_memory_security = ON")
        cipher_version = connection.execute("PRAGMA cipher_version").fetchone()
        if not cipher_version or not cipher_version[0]:
            raise DatabaseSecurityError("the loaded SQLite driver does not provide SQLCipher")
        # Force page decryption now so a wrong key or plaintext file fails closed.
        connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
        connection.row_factory = sqlcipher.Row
        return connection
    except Exception as exc:
        connection.close()
        if isinstance(exc, DatabaseSecurityError):
            raise
        raise DatabaseSecurityError(
            "could not decrypt database; check the key or migrate the plaintext database first"
        ) from exc
