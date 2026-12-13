"""Verify LIVE PostgreSQL least privilege, fixed-tenant RLS and scratch restore.

This runs only against the disposable LIVE Compose stack created by the CI
workflow. It creates and removes one rolled-back-free RLS sentinel and one
scratch restore database; it never writes to the user's persistent deployment.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
from typing import Any


PROJECT = "chain2wire-live-ci"
COMPOSE = [
    "docker", "compose",
    "--project-name", PROJECT,
    "--env-file", ".env.live",
    "-f", "docker-compose.yml",
    "-f", "compose.live.yaml",
    "--profile", "live",
]


def read_dotenv(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in open(path, encoding="utf-8"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key] = value
    return values


def require_identifier(value: str, name: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", value):
        raise RuntimeError(f"{name} is not a safe lower-case PostgreSQL identifier")
    return value


def _container_command(
    args: list[str],
    *,
    password: str,
    timeout: int = 60,
    allow_failure: bool = False,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PGPASSWORD"] = password
    command = [
        *COMPOSE, "exec", "-T", "-e", "PGPASSWORD",
        "live-postgres", *args,
    ]
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )
    if not allow_failure and result.returncode != 0:
        detail = (result.stderr or result.stdout)[-1800:]
        raise RuntimeError(
            f"PostgreSQL container command failed ({args[0]}): {detail}"
        )
    return result


def _psql(
    *,
    user: str,
    password: str,
    database: str,
    sql: str,
    allow_failure: bool = False,
) -> subprocess.CompletedProcess[str]:
    return _container_command(
        [
            "psql", "-X", "-w", "-v", "ON_ERROR_STOP=1",
            "-h", "127.0.0.1", "-U", user, "-d", database,
            "-A", "-t", "-F", "|", "-c", sql,
        ],
        password=password,
        allow_failure=allow_failure,
    )


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _expect_denied(
    *,
    label: str,
    user: str,
    password: str,
    database: str,
    sql: str,
    expected_error: str = "permission denied",
) -> None:
    result = _psql(
        user=user, password=password, database=database,
        sql=sql, allow_failure=True,
    )
    if result.returncode == 0:
        raise RuntimeError(f"{label}: restricted runtime role unexpectedly succeeded")
    combined = (result.stderr + result.stdout).lower()
    if expected_error.lower() not in combined:
        raise RuntimeError(
            f"{label}: expected a PostgreSQL denial ({expected_error}); "
            f"received: {combined[-1000:]}"
        )


def verify_role_and_rls(settings: dict[str, str]) -> dict[str, Any]:
    database = require_identifier(settings["LIVE_POSTGRES_DB"], "LIVE_POSTGRES_DB")
    owner = require_identifier(settings["LIVE_POSTGRES_USER"], "LIVE_POSTGRES_USER")
    runtime = require_identifier(
        settings["LIVE_POSTGRES_RUNTIME_USER"], "LIVE_POSTGRES_RUNTIME_USER"
    )
    admin_password = settings["LIVE_POSTGRES_PASSWORD"]
    runtime_password = settings["LIVE_POSTGRES_RUNTIME_PASSWORD"]

    role_flags = _psql(
        user=owner, password=admin_password, database=database,
        sql=(
            "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, "
            "rolinherit, rolbypassrls "
            f"FROM pg_roles WHERE rolname={_literal(runtime)}"
        ),
    ).stdout.strip()
    if role_flags != "t|f|f|f|f|f":
        raise RuntimeError(
            "LIVE runtime role must LOGIN without SUPERUSER, CREATEDB, "
            "CREATEROLE, INHERIT or BYPASSRLS"
        )

    membership_count = _psql(
        user=owner, password=admin_password, database=database,
        sql=(
            "SELECT count(*) FROM pg_auth_members "
            f"WHERE member=(SELECT oid FROM pg_roles WHERE rolname={_literal(runtime)})"
        ),
    ).stdout.strip()
    if membership_count != "0":
        raise RuntimeError("LIVE runtime role unexpectedly inherits or can assume another role")

    expected_rls_tables = {
        "soc_records", "soc_incidents", "soc_decisions", "soc_audit_log",
        "soc_demo_runs", "soc_demo_run_events", "soc_demo_state",
    }
    policy_rows = _psql(
        user=owner, password=admin_password, database=database,
        sql=(
            "SELECT tablename || '|' || policyname || '|' || permissive || '|' "
            "|| COALESCE(qual, '') || '|' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname='live' "
            "AND tablename = ANY (ARRAY["
            "'soc_records','soc_incidents','soc_decisions','soc_audit_log',"
            "'soc_demo_runs','soc_demo_run_events','soc_demo_state']) "
            "ORDER BY tablename, policyname"
        ),
    ).stdout.strip().splitlines()
    if len(policy_rows) != len(expected_rls_tables):
        raise RuntimeError(
            "LIVE schema must have exactly one policy per SOC table, with no "
            f"additional permissive policies: {policy_rows!r}"
        )
    policy_tables = set()
    for policy in policy_rows:
        table, policy_name, permissive, using_clause, check_clause = policy.split("|", 4)
        policy_tables.add(table)
        if (
            table not in expected_rls_tables
            or policy_name != "soc_tenant_isolation"
            or permissive != "PERMISSIVE"
            or "'LIVE'" not in using_clause
            or "'LIVE'" not in check_clause
            or "app.soc_tenant" in using_clause.lower()
            or "app.soc_tenant" in check_clause.lower()
        ):
            raise RuntimeError(
                f"LIVE RLS policy set is not exclusively fixed to tenant LIVE: {policy!r}"
            )
    if policy_tables != expected_rls_tables:
        raise RuntimeError(
            f"LIVE RLS policy table coverage mismatch: {policy_tables!r}"
        )
    rls_flags = _psql(
        user=owner, password=admin_password, database=database,
        sql=(
            "SELECT c.relname || '|' || c.relrowsecurity::text || '|' || c.relforcerowsecurity::text "
            "FROM pg_class AS c JOIN pg_namespace AS n ON n.oid=c.relnamespace "
            "WHERE n.nspname='live' AND c.relname = ANY (ARRAY["
            "'soc_records','soc_incidents','soc_decisions','soc_audit_log',"
            "'soc_demo_runs','soc_demo_run_events','soc_demo_state']) "
            "ORDER BY c.relname"
        ),
    ).stdout.strip().splitlines()
    if len(rls_flags) != len(expected_rls_tables) or any(
        not line.endswith("|true|true") for line in rls_flags
    ):
        raise RuntimeError(
            f"LIVE SOC tables must all ENABLE and FORCE RLS: {rls_flags!r}"
        )

    expected: dict[str, dict[str, bool]] = {
        "public.live_events": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "public.live_alerts": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "public.live_incident_evidence": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "public.live_audit_log": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "public.live_schema_migrations": {"SELECT": True, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "public.live_incidents": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False},
        "public.live_worker_heartbeats": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False},
        "public.live_rate_limits": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False},
        "public.live_soar_rate_limits": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": True, "TRUNCATE": False},
        "live.soc_records": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "live.soc_audit_log": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "live.soc_schema_migrations": {"SELECT": True, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "live.soc_demo_runs": {"SELECT": False, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "live.soc_demo_run_events": {"SELECT": False, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
        "live.soc_demo_state": {"SELECT": False, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
    }
    checked = 0
    for table, privileges in expected.items():
        for privilege, wanted in privileges.items():
            query = (
                f"SELECT has_table_privilege({_literal(runtime)}, "
                f"{_literal(table)}, {_literal(privilege)})"
            )
            actual = _psql(
                user=owner, password=admin_password, database=database, sql=query
            ).stdout.strip()
            if actual != ("t" if wanted else "f"):
                raise RuntimeError(
                    f"grant matrix mismatch for {runtime} on {table}: "
                    f"{privilege} expected {wanted}, got {actual}"
                )
            checked += 1

    denied = [
        ("live event deletion", "DELETE FROM public.live_events WHERE false;"),
        ("live audit mutation", "UPDATE public.live_audit_log SET details='{}'::jsonb WHERE false;"),
        (
            "migration metadata insertion",
            "INSERT INTO public.live_schema_migrations(version) VALUES ('ci-forbidden-migration');",
        ),
        ("SOC record mutation", "UPDATE live.soc_records SET payload='{}'::jsonb WHERE false;"),
        ("SOC record deletion", "DELETE FROM live.soc_records WHERE false;"),
        ("SOC demo-state visibility", "SELECT * FROM live.soc_demo_runs LIMIT 1;"),
    ]
    for label, sql in denied:
        _expect_denied(
            label=label, user=runtime, password=runtime_password,
            database=database, sql=sql,
        )

    sentinel = "ci-rls-" + secrets.token_hex(10)
    sentinel_sql = (
        "INSERT INTO live.soc_records "
        "(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) "
        f"VALUES ('DEMO', {_literal(sentinel)}, 'security_telemetry', "
        "'ci-cross-tenant-probe', '{}'::jsonb, repeat('0', 64))"
    )
    _psql(
        user=owner, password=admin_password, database=database,
        sql=sentinel_sql,
    )
    try:
        spoofed_read = _psql(
            user=runtime, password=runtime_password, database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO live, public; "
                "SELECT set_config('app.soc_tenant', 'DEMO', true); "
                "SELECT current_user || '|' || session_user || '|' "
                "|| current_setting('row_security') || '|' || count(*)::text "
                "|| '|' || COALESCE(string_agg(tenant_id, ','), '') "
                f"FROM live.soc_records WHERE record_id={_literal(sentinel)}; "
                "COMMIT"
            ),
        ).stdout.strip().splitlines()
        # psql -A -t still emits command-status lines for BEGIN/SET/COMMIT.
        # Select the actual pipe-delimited SELECT row instead of the trailing COMMIT.
        result_rows = [line for line in spoofed_read if line.count("|") == 4]
        result_row = result_rows[-1] if len(result_rows) == 1 else ""
        result_fields = result_row.split("|") if result_row else []
        if len(result_fields) != 5 or result_fields[0] != runtime or result_fields[1] != runtime or result_fields[2] != "on" or result_fields[3] != "0" or result_fields[4] != "":
            raise RuntimeError(
                "LIVE RLS read-isolation probe did not hide the DEMO sentinel; "
                f"runtime={runtime!r}, output={spoofed_read!r}, "
                f"policies={policy_rows!r}, rls_flags={rls_flags!r}"
            )

        _expect_denied(
            label="spoofed-tenant SOC record insertion",
            user=runtime, password=runtime_password, database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO live, public; "
                "SELECT set_config('app.soc_tenant', 'DEMO', true); "
                f"INSERT INTO live.soc_records "
                f"(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) "
                f"VALUES ('DEMO', {_literal(sentinel + '-write')}, "
                "'security_telemetry', 'ci-cross-tenant-probe', '{}'::jsonb, repeat('0', 64)); "
                "COMMIT"
            ),
            expected_error="row-level security",
        )
    finally:
        _psql(
            user=owner, password=admin_password, database=database,
            sql=f"DELETE FROM live.soc_records WHERE record_id LIKE {_literal(sentinel + '%')}",
        )

    return {
        "role": runtime,
        "role_flags": role_flags,
        "role_memberships": int(membership_count),
        "table_privileges_checked": checked,
        "explicit_permission_denials": len(denied),
        "rls_policies_checked": len(policy_rows),
        "rls_tables_forced": len(rls_flags),
        "spoofed_tenant_read_denied": True,
        "spoofed_tenant_insert_denied": True,
    }


def _database_snapshot(
    *, user: str, password: str, database: str
) -> str:
    tables = [
        "public.live_events",
        "public.live_alerts",
        "public.live_incidents",
        "public.live_incident_evidence",
        "public.live_audit_log",
        "public.live_rate_limits",
        "public.live_soar_rate_limits",
        "public.live_worker_heartbeats",
        "live.soc_records",
        "live.soc_incidents",
        "live.soc_decisions",
        "live.soc_audit_log",
    ]
    counts = [
        f"(SELECT count(*) FROM {table})::text"
        for table in tables
    ]
    live_audit_breaks = (
        "SELECT count(*) FROM ("
        "SELECT previous_hash, lag(entry_hash) OVER (ORDER BY audit_id) AS prior_hash "
        "FROM public.live_audit_log) AS chain "
        "WHERE previous_hash IS DISTINCT FROM prior_hash"
    )
    soc_audit_breaks = (
        "SELECT count(*) FROM ("
        "SELECT previous_hash, lag(entry_hash) OVER (ORDER BY audit_id) AS prior_hash "
        "FROM live.soc_audit_log) AS chain "
        "WHERE previous_hash IS DISTINCT FROM prior_hash"
    )
    query = (
        "SELECT " + " || '|' || ".join(counts)
        + f" || '|' || ({live_audit_breaks})::text"
        + f" || '|' || ({soc_audit_breaks})::text"
    )
    return _psql(user=user, password=password, database=database, sql=query).stdout.strip()


def verify_scratch_database_restore(settings: dict[str, str]) -> dict[str, Any]:
    source_db = require_identifier(settings["LIVE_POSTGRES_DB"], "LIVE_POSTGRES_DB")
    owner = require_identifier(settings["LIVE_POSTGRES_USER"], "LIVE_POSTGRES_USER")
    password = settings["LIVE_POSTGRES_PASSWORD"]
    restore_db = "c2w_restore_" + secrets.token_hex(6)
    dump_path = "/tmp/" + restore_db + ".dump"
    dump_created = False
    db_created = False
    try:
        _container_command(
            [
                "pg_dump", "-w", "-h", "127.0.0.1", "-U", owner,
                "--dbname", source_db, "--format=custom",
                "--no-owner", "--no-acl", "--file", dump_path,
            ],
            password=password,
            timeout=120,
        )
        dump_created = True
        digest_output = _container_command(
            ["sha256sum", dump_path], password=password
        ).stdout.strip()
        digest = digest_output.split()[0] if digest_output else ""
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise RuntimeError("scratch pg_dump did not produce a valid SHA-256 digest")

        _container_command(
            ["createdb", "-w", "-h", "127.0.0.1", "-U", owner, restore_db],
            password=password,
        )
        db_created = True
        _container_command(
            [
                "pg_restore", "-w", "-h", "127.0.0.1", "-U", owner,
                "--no-owner", "--no-acl", "--exit-on-error",
                "--single-transaction", "--dbname", restore_db, dump_path,
            ],
            password=password,
            timeout=120,
        )

        source_snapshot = _database_snapshot(
            user=owner, password=password, database=source_db
        )
        restored_snapshot = _database_snapshot(
            user=owner, password=password, database=restore_db
        )
        if source_snapshot != restored_snapshot:
            raise RuntimeError(
                "scratch PostgreSQL restore differs from source counts/audit-chain continuity"
            )
        return {
            "backup_sha256": digest,
            "restored_database": restore_db,
            "table_and_audit_checks": len(source_snapshot.split("|")),
            "source_restore_snapshot_match": True,
        }
    finally:
        if db_created:
            _container_command(
                ["dropdb", "-w", "-h", "127.0.0.1", "-U", owner, "--if-exists", restore_db],
                password=password,
                allow_failure=True,
            )
        if dump_created:
            _container_command(["rm", "-f", dump_path], password=password, allow_failure=True)


def main() -> None:
    settings = read_dotenv(".env.live")
    role_report = verify_role_and_rls(settings)
    restore_report = verify_scratch_database_restore(settings)
    print(json.dumps({
        "passed": True,
        "mode": "LIVE",
        "role_and_rls": role_report,
        "scratch_restore": restore_report,
        "scope": "ephemeral Compose database only; not off-host backup or disaster-recovery acceptance",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
