from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from services.live.postgres import PostgresLiveRepository


class FakeResult:
    def __init__(self, row: dict[str, Any] | None = None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, *, revoked: bool = False, inserted: bool = True):
        self.revoked = revoked
        self.inserted = inserted
        self.existing_expiry = datetime(2030, 1, 1, tzinfo=timezone.utc)
        self.calls: list[tuple[str, Any]] = []
        self.in_transaction = False

    @contextmanager
    def transaction(self):
        self.in_transaction = True
        yield

    def execute(self, statement: str, params: Any = None, **_kwargs):
        self.calls.append((statement, params))
        if "SELECT 1" in statement:
            return FakeResult({"exists": 1} if self.revoked else None)
        if "SELECT entry_hash" in statement:
            return FakeResult(None)
        if "SELECT expires_at" in statement and "live_token_revocations" in statement:
            return FakeResult({"expires_at": self.existing_expiry})
        if "INSERT INTO live_token_revocations" in statement:
            row = {"jti_sha256": params[0], "expires_at": params[4]} if self.inserted else None
            return FakeResult(row)
        return FakeResult(None)


class FakePool:
    def __init__(self, connection: FakeConnection):
        self.conn = connection

    @contextmanager
    def connection(self):
        yield self.conn


def repository(connection: FakeConnection) -> PostgresLiveRepository:
    instance = object.__new__(PostgresLiveRepository)
    instance.pool = FakePool(connection)
    return instance


def test_revocation_lookup_queries_hashed_jti_and_requires_active_expiry():
    raw_jti = "opaque-live-jti-do-not-store"
    connection = FakeConnection(revoked=True)
    repo = repository(connection)

    assert repo.is_token_revoked(raw_jti) is True

    statement, params = connection.calls[-1]
    assert "expires_at > now()" in statement
    assert params == (repo._jti_fingerprint(raw_jti),)
    assert raw_jti not in repr(params)


def test_revoke_token_stores_only_hash_and_audits_in_same_transaction():
    raw_jti = "opaque-live-jti-do-not-store"
    connection = FakeConnection(inserted=True)
    repo = repository(connection)

    result = repo.revoke_token(
        raw_jti,
        actor_id="admin-operator-17",
        reason="operator requested rotation",
    )

    assert result["revoked"] is True
    assert result["newly_revoked"] is True
    assert result["jti_sha256"] == repo._jti_fingerprint(raw_jti)
    assert connection.in_transaction is True

    insert_call = next(
        call for call in connection.calls if "INSERT INTO live_token_revocations" in call[0]
    )
    assert raw_jti not in repr(insert_call[1])
    assert insert_call[1][0] == repo._jti_fingerprint(raw_jti)
    assert insert_call[1][3] + timedelta(minutes=61) == insert_call[1][4]

    audit_call = next(
        call for call in connection.calls if "INSERT INTO live_audit_log" in call[0]
    )
    assert audit_call[1][0] == "auth.token.revoked"
    assert raw_jti not in repr(audit_call[1])


def test_revoke_token_is_idempotent_and_returns_the_persisted_expiry():
    connection = FakeConnection(inserted=False)
    repo = repository(connection)

    result = repo.revoke_token("duplicate-jti", actor_id="admin-operator-17")

    assert result["revoked"] is True
    assert result["newly_revoked"] is False
    assert result["expires_at"] == connection.existing_expiry.isoformat()
    audit_call = next(
        call for call in connection.calls if "INSERT INTO live_audit_log" in call[0]
    )
    assert audit_call[1][0] == "auth.token.revoke_noop"
    assert connection.existing_expiry.isoformat() in audit_call[1][5]


def test_revoke_token_rejects_unbounded_actor_or_reason_before_database_write():
    connection = FakeConnection()
    repo = repository(connection)

    with pytest.raises(ValueError, match="actor identity"):
        repo.revoke_token("jti", actor_id=" " * 2)
    with pytest.raises(ValueError, match="at most 256"):
        repo.revoke_token("jti", actor_id="admin", reason="x" * 257)

    assert connection.calls == []
