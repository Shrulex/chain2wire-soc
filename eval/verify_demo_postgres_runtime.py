"""Verify DEMO PostgreSQL role grants and fixed-tenant RLS on its ephemeral stack."""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
from typing import Any

PROJECT = "chain2wire-demo-ci"
COMPOSE = [
    "docker", "compose", "--project-name", PROJECT, "--env-file", ".env.demo",
    "-f", "docker-compose.yml", "-f", "compose.demo.yaml", "--profile", "demo",
]


def read_dotenv(path: str = ".env.demo") -> dict[str, str]:
    values: dict[str, str] = {}
    for line in open(path, encoding="utf-8"):
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue
        key, item = value.split("=", 1)
        values[key] = item
    return values


def identifier(value: str, label: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", value):
        raise RuntimeError(f"{label} is not a safe PostgreSQL identifier")
    return value


def psql(
    *, user: str, password: str, database: str, sql: str,
    allow_failure: bool = False,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PGPASSWORD"] = password
    result = subprocess.run(
        [
            *COMPOSE, "exec", "-T", "-e", "PGPASSWORD", "demo-postgres",
            "psql", "-X", "-w", "-v", "ON_ERROR_STOP=1",
            "-h", "127.0.0.1", "-U", user, "-d", database,
            "-A", "-t", "-F", "|", "-c", sql,
        ],
        check=False, capture_output=True, text=True, env=env, timeout=45,
    )
    if result.returncode and not allow_failure:
        detail = (result.stderr or result.stdout)[-1600:]
        raise RuntimeError(f"DEMO PostgreSQL command failed: {detail}")
    return result


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def denied(
    *, label: str, user: str, password: str, database: str,
    sql: str, error: str = "permission denied",
) -> None:
    result = psql(
        user=user, password=password, database=database,
        sql=sql, allow_failure=True,
    )
    if result.returncode == 0:
        raise RuntimeError(f"{label}: DEMO runtime role unexpectedly succeeded")
    detail = (result.stderr + result.stdout).lower()
    if error.lower() not in detail:
        raise RuntimeError(f"{label}: expected {error!r}; received {detail[-900:]!r}")


def verify(settings: dict[str, str]) -> dict[str, Any]:
    db = identifier(settings["DEMO_POSTGRES_DB"], "DEMO_POSTGRES_DB")
    owner = identifier(settings["DEMO_POSTGRES_USER"], "DEMO_POSTGRES_USER")
    runtime = identifier(settings["DEMO_POSTGRES_RUNTIME_USER"], "DEMO_POSTGRES_RUNTIME_USER")
    owner_password = settings["DEMO_POSTGRES_PASSWORD"]
    runtime_password = settings["DEMO_POSTGRES_RUNTIME_PASSWORD"]

    flags = psql(
        user=owner, password=owner_password, database=db,
        sql=(
            "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, "
            f"rolinherit, rolbypassrls FROM pg_roles WHERE rolname={literal(runtime)}"
        ),
    ).stdout.strip()
    if flags != "t|f|f|f|f|f":
        raise RuntimeError(f"DEMO runtime role has unsafe flags: {flags!r}")
    memberships = psql(
        user=owner, password=owner_password, database=db,
        sql=(
            "SELECT count(*) FROM pg_auth_members "
            f"WHERE member=(SELECT oid FROM pg_roles WHERE rolname={literal(runtime)})"
        ),
    ).stdout.strip()
    if memberships != "0":
        raise RuntimeError("DEMO runtime role unexpectedly belongs to another PostgreSQL role")

    tables = {
        "soc_records": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False},
        "soc_incidents": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False},
        "soc_decisions": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False},
        "soc_audit_log": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "soc_demo_runs": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False},
        "soc_demo_run_events": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "soc_demo_state": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False},
        "soc_schema_migrations": {"SELECT": True, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
    }
    checked = 0
    for table, privileges in tables.items():
        for privilege, expected in privileges.items():
            actual = psql(
                user=owner, password=owner_password, database=db,
                sql=(
                    f"SELECT has_table_privilege({literal(runtime)}, "
                    f"{literal('demo.' + table)}, {literal(privilege)})"
                ),
            ).stdout.strip()
            if actual != ("t" if expected else "f"):
                raise RuntimeError(
                    f"DEMO grant mismatch on demo.{table} {privilege}: "
                    f"expected={expected}, actual={actual}"
                )
            checked += 1

    rls_tables = set(tables) - {"soc_schema_migrations"}
    policy_rows = psql(
        user=owner, password=owner_password, database=db,
        sql=(
            "SELECT tablename || '|' || policyname || '|' || permissive || '|' "
            "|| COALESCE(qual, '') || '|' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname='demo' "
            "AND tablename = ANY (ARRAY["
            "'soc_records','soc_incidents','soc_decisions','soc_audit_log',"
            "'soc_demo_runs','soc_demo_run_events','soc_demo_state']) "
            "ORDER BY tablename, policyname"
        ),
    ).stdout.strip().splitlines()
    if len(policy_rows) != len(rls_tables):
        raise RuntimeError(f"DEMO schema must have exactly seven tenant policies: {policy_rows!r}")
    found_tables = set()
    for row in policy_rows:
        table, name, permissive, using_clause, check_clause = row.split("|", 4)
        found_tables.add(table)
        if (
            name != "soc_tenant_isolation" or permissive != "PERMISSIVE"
            or "'DEMO'" not in using_clause or "'DEMO'" not in check_clause
            or "app.soc_tenant" in using_clause.lower()
            or "app.soc_tenant" in check_clause.lower()
        ):
            raise RuntimeError(f"DEMO RLS policy is not exclusively fixed to DEMO: {row!r}")
    if found_tables != rls_tables:
        raise RuntimeError(f"DEMO RLS policy table coverage mismatch: {found_tables!r}")

    rls_flags = psql(
        user=owner, password=owner_password, database=db,
        sql=(
            "SELECT c.relname || '|' || c.relrowsecurity::text || '|' || c.relforcerowsecurity::text "
            "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='demo' AND c.relname = ANY (ARRAY["
            "'soc_records','soc_incidents','soc_decisions','soc_audit_log',"
            "'soc_demo_runs','soc_demo_run_events','soc_demo_state']) "
            "ORDER BY c.relname"
        ),
    ).stdout.strip().splitlines()
    if len(rls_flags) != 7 or any(not row.endswith("|true|true") for row in rls_flags):
        raise RuntimeError(f"DEMO SOC tables must ENABLE and FORCE RLS: {rls_flags!r}")

    # DEMO must not have a LIVE schema or public-schema LIVE data-plane tables.
    other_schema = psql(
        user=owner, password=owner_password, database=db,
        sql="SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='live')",
    ).stdout.strip()
    if other_schema != "f":
        raise RuntimeError("DEMO database unexpectedly contains a LIVE schema")
    public_live = psql(
        user=owner, password=owner_password, database=db,
        sql=(
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname='public' AND c.relname LIKE 'live_%' AND c.relkind IN ('r','p','v','m')"
        ),
    ).stdout.strip()
    if public_live != "0":
        raise RuntimeError("DEMO database unexpectedly contains public LIVE data-plane tables")

    forbidden = [
        ("SOC record mutation", "UPDATE demo.soc_records SET payload='{}'::jsonb WHERE false;"),
        ("SOC audit mutation", "UPDATE demo.soc_audit_log SET tenant_id='DEMO' WHERE false;"),
        ("SOC audit deletion", "DELETE FROM demo.soc_audit_log WHERE false;"),
        ("DEMO event history deletion", "DELETE FROM demo.soc_demo_run_events WHERE false;"),
        ("DEMO state deletion", "DELETE FROM demo.soc_demo_state WHERE false;"),
        ("SOC records truncate", "TRUNCATE demo.soc_records;"),
        (
            "SOC migration insertion",
            "INSERT INTO demo.soc_schema_migrations(version, checksum_sha256) "
            "VALUES ('ci-forbidden-migration', repeat('0',64));",
        ),
    ]
    for label, sql in forbidden:
        denied(label=label,user=runtime,password=runtime_password,database=db,sql=sql)

    sentinel = "ci-demo-rls-" + secrets.token_hex(10)
    psql(
        user=owner,password=owner_password,database=db,
        sql=(
            "INSERT INTO demo.soc_records "
            "(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) "
            f"VALUES ('DEMO', {literal(sentinel)}, 'security_telemetry', "
            "'ci-cross-tenant-probe', '{}'::jsonb, repeat('0',64))"
        ),
    )
    try:
        output = psql(
            user=runtime,password=runtime_password,database=db,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant', 'LIVE', true); "
                "SELECT current_user || '|' || session_user || '|' "
                "|| current_setting('row_security') || '|' || count(*)::text "
                "|| '|' || COALESCE(string_agg(tenant_id, ','), '') "
                f"FROM demo.soc_records WHERE record_id={literal(sentinel)}; COMMIT"
            ),
        ).stdout.strip().splitlines()
        rows = [line for line in output if line.count("|") == 4]
        fields = rows[0].split("|") if len(rows) == 1 else []
        if (
            len(fields) != 5 or fields[0] != runtime or fields[1] != runtime
            or fields[2] != "on" or fields[3] != "0" or fields[4] != ""
        ):
            raise RuntimeError(f"DEMO runtime could read a row after spoofing LIVE tenant: {output!r}")
        denied(
            label="spoofed-LIVE tenant insert",
            user=runtime,password=runtime_password,database=db,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant','LIVE',true); "
                f"INSERT INTO demo.soc_records "
                "(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) "
                f"VALUES ('LIVE', {literal(sentinel + '-write')}, 'security_telemetry', "
                "'ci-cross-tenant-probe', '{}'::jsonb, repeat('0',64)); COMMIT"
            ),
            error="row-level security",
        )
        # DEMO reset may delete its own row, but not a row tagged for LIVE.
        removed = psql(
            user=runtime,password=runtime_password,database=db,
            sql=(
                "DELETE FROM demo.soc_records "
                f"WHERE record_id={literal(sentinel)} RETURNING record_id"
            ),
        ).stdout.strip()
        if sentinel not in removed:
            raise RuntimeError("DEMO runtime could not delete its own test row for reset")
    finally:
        psql(
            user=owner,password=owner_password,database=db,
            sql=(
                "DELETE FROM demo.soc_records "
                f"WHERE record_id LIKE {literal(sentinel + '%')}"
            ),
        )

    return {
        "passed": True,
        "mode": "DEMO",
        "role": runtime,
        "role_flags": flags,
        "role_memberships": int(memberships),
        "table_privileges_checked": checked,
        "forbidden_operations_denied": len(forbidden),
        "rls_policies_checked": len(policy_rows),
        "rls_tables_forced": len(rls_flags),
        "live_schema_absent": True,
        "public_live_tables_absent": True,
        "spoofed_tenant_read_denied": True,
        "spoofed_tenant_insert_denied": True,
        "demo_reset_own_row_allowed": True,
    }


def main() -> None:
    result = verify(read_dotenv())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
