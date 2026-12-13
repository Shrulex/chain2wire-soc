"""Apply checksum-pinned shared SOC engine migrations to a tenant schema."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path


TENANT_MIGRATION_TOKEN = "__SOC_TENANT__"
TENANT_SCHEMA_TOKEN = "__SOC_SCHEMA__"


def render_migration(sql: str, *, mode: str, schema: str | None = None) -> str:
    """Render a mode-bound migration without trusting PostgreSQL search_path."""
    selected_mode = mode.strip().lower()
    if selected_mode not in {"demo", "live"}:
        raise RuntimeError("SOC_MODE must be demo or live for PostgreSQL migration")
    selected_schema = (schema or selected_mode).strip().lower()
    if selected_schema != selected_mode:
        raise RuntimeError("SOC_DATABASE_SCHEMA must match SOC_MODE for tenant RLS")
    tenant = selected_mode.upper()
    rendered = sql.replace(TENANT_MIGRATION_TOKEN, tenant)
    rendered = rendered.replace(TENANT_SCHEMA_TOKEN, selected_schema)
    if TENANT_MIGRATION_TOKEN in rendered or TENANT_SCHEMA_TOKEN in rendered:
        raise RuntimeError("unrendered tenant/schema token remains in SOC migration")
    return rendered


def apply_soc_migrations(
    database_url: str | None = None,
    *,
    mode: str | None = None,
    schema: str | None = None,
    migrations_dir: str | Path | None = None,
) -> None:
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("install the live extra to migrate PostgreSQL SOC storage") from exc

    selected_mode = (mode or os.getenv("SOC_MODE", "")).strip().lower()
    if selected_mode not in {"demo", "live"}:
        raise RuntimeError("SOC_MODE must be demo or live for PostgreSQL migration")
    target_schema = (schema or os.getenv("SOC_DATABASE_SCHEMA") or selected_mode).strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,30}", target_schema):
        raise RuntimeError("SOC_DATABASE_SCHEMA must be a safe SQL identifier")
    url = database_url or os.getenv("SOC_DATABASE_URL")
    if not url:
        raise RuntimeError("SOC_DATABASE_URL is required")

    directory = Path(migrations_dir) if migrations_dir else Path(__file__).with_name("migrations")
    with psycopg.connect(url) as conn:
        conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{target_schema}"')
        conn.execute(f'SET search_path TO "{target_schema}", public')
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS soc_schema_migrations (
                version TEXT PRIMARY KEY,
                checksum_sha256 CHAR(64) NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )

    for path in sorted(directory.glob("*.sql")):
        source_sql = path.read_text(encoding="utf-8")
        sql = render_migration(source_sql, mode=selected_mode, schema=target_schema)
        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        with psycopg.connect(url) as conn:
            conn.execute(f'SET search_path TO "{target_schema}", public')
            conn.execute("SELECT pg_advisory_xact_lock(731924630)")
            row = conn.execute(
                "SELECT checksum_sha256 FROM soc_schema_migrations WHERE version=%s",
                (path.stem,),
            ).fetchone()
            if row:
                if str(row[0]).strip() != checksum:
                    raise RuntimeError(
                        f"migration {path.stem} was changed after application; "
                        "add a new forward-only migration"
                    )
                continue
            conn.execute(sql, prepare=False)
            conn.execute(
                """
                INSERT INTO soc_schema_migrations(version, checksum_sha256)
                VALUES (%s, %s)
                """,
                (path.stem, checksum),
            )


if __name__ == "__main__":
    apply_soc_migrations()
