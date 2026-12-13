"""Verify DEMO PostgreSQL least privilege, fixed-tenant RLS and reset boundary.

Runs only against the disposable DEMO Compose profile in GitHub Actions. It
creates synthetic sentinel rows, proves the app role cannot see or delete a
LIVE-labelled row in the DEMO schema, checks DEMO reset-only delete privileges,
then exercises the API reset endpoint with the dedicated reset token.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


PROJECT = "chain2wire-demo-ci"
COMPOSE = [
    "docker", "compose",
    "--project-name", PROJECT,
    "--env-file", ".env.demo",
    "-f", "docker-compose.yml",
    "-f", "compose.demo.yaml",
    "--profile", "demo",
]

RLS_TABLES = (
    "soc_records",
    "soc_incidents",
    "soc_decisions",
    "soc_audit_log",
    "soc_demo_runs",
    "soc_demo_run_events",
    "soc_demo_state",
)

# Exact privileges granted by scripts/create_soc_runtime_role.sh for DEMO.
# DELETE is intentionally limited to the four tables needed by DEMO reset.
EXPECTED_TABLE_PRIVILEGES: dict[str, dict[str, bool]] = {
    "demo.soc_records": {
        "SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": True, "TRUNCATE": False,
    },
    "demo.soc_incidents": {
        "SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False,
    },
    "demo.soc_decisions": {
        "SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False,
    },
    "demo.soc_audit_log": {
        "SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False,
    },
    "demo.soc_demo_runs": {
        "SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": True, "TRUNCATE": False,
    },
    "demo.soc_demo_run_events": {
        "SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False,
    },
    "demo.soc_demo_state": {
        "SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False,
    },
    "demo.soc_schema_migrations": {
        "SELECT": True, "INSERT": False, "UPDATE": False, "DELETE": False, "TRUNCATE": False,
    },
}


def read_dotenv(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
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


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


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
        "demo-postgres", *args,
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
        raise RuntimeError(f"DEMO PostgreSQL command failed ({args[0]}): {detail}")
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
        user=user,
        password=password,
        database=database,
        sql=sql,
        allow_failure=True,
    )
    if result.returncode == 0:
        raise RuntimeError(f"{label}: restricted DEMO runtime role unexpectedly succeeded")
    combined = (result.stderr + result.stdout).lower()
    if expected_error.lower() not in combined:
        raise RuntimeError(
            f"{label}: expected PostgreSQL denial ({expected_error}); "
            f"received: {combined[-1000:]}"
        )


def _count(*, user: str, password: str, database: str, record_id: str) -> int:
    output = _psql(
        user=user,
        password=password,
        database=database,
        sql=f"SELECT count(*) FROM demo.soc_records WHERE record_id={_literal(record_id)}",
    ).stdout.strip()
    try:
        return int(output)
    except ValueError as exc:
        raise RuntimeError(f"unexpected sentinel count result: {output!r}") from exc


def verify_role_and_rls(settings: dict[str, str]) -> dict[str, Any]:
    database = require_identifier(settings["DEMO_POSTGRES_DB"], "DEMO_POSTGRES_DB")
    owner = require_identifier(settings["DEMO_POSTGRES_USER"], "DEMO_POSTGRES_USER")
    runtime = require_identifier(
        settings["DEMO_POSTGRES_RUNTIME_USER"], "DEMO_POSTGRES_RUNTIME_USER"
    )
    admin_password = settings["DEMO_POSTGRES_PASSWORD"]
    runtime_password = settings["DEMO_POSTGRES_RUNTIME_PASSWORD"]

    role_flags = _psql(
        user=owner,
        password=admin_password,
        database=database,
        sql=(
            "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, "
            "rolinherit, rolbypassrls "
            f"FROM pg_roles WHERE rolname={_literal(runtime)}"
        ),
    ).stdout.strip()
    if role_flags != "t|f|f|f|f|f":
        raise RuntimeError(
            "DEMO runtime role must LOGIN without SUPERUSER, CREATEDB, "
            "CREATEROLE, INHERIT or BYPASSRLS"
        )

    membership_count = _psql(
        user=owner,
        password=admin_password,
        database=database,
        sql=(
            "SELECT count(*) FROM pg_auth_members "
            f"WHERE member=(SELECT oid FROM pg_roles WHERE rolname={_literal(runtime)})"
        ),
    ).stdout.strip()
    if membership_count != "0":
        raise RuntimeError("DEMO runtime role unexpectedly inherits or can assume another role")

    table_array = ",".join(_literal(table) for table in RLS_TABLES)
    policy_rows = _psql(
        user=owner,
        password=admin_password,
        database=database,
        sql=(
            "SELECT tablename || '|' || policyname || '|' || permissive || '|' "
            "|| COALESCE(qual, '') || '|' || COALESCE(with_check, '') "
            "FROM pg_policies WHERE schemaname='demo' "
            f"AND tablename = ANY (ARRAY[{table_array}]) "
            "ORDER BY tablename, policyname"
        ),
    ).stdout.strip().splitlines()
    if len(policy_rows) != len(RLS_TABLES):
        raise RuntimeError(
            "DEMO schema must have exactly one RLS policy per SOC table, with no "
            f"additional permissive policies: {policy_rows!r}"
        )

    policy_tables: set[str] = set()
    for policy in policy_rows:
        table, policy_name, permissive, using_clause, check_clause = policy.split("|", 4)
        policy_tables.add(table)
        if (
            table not in RLS_TABLES
            or policy_name != "soc_tenant_isolation"
            or permissive != "PERMISSIVE"
            or "'DEMO'" not in using_clause
            or "'DEMO'" not in check_clause
            or "app.soc_tenant" in using_clause.lower()
            or "app.soc_tenant" in check_clause.lower()
            or "'LIVE'" in using_clause
            or "'LIVE'" in check_clause
        ):
            raise RuntimeError(f"DEMO RLS policy is not exclusively fixed to tenant DEMO: {policy!r}")
    if policy_tables != set(RLS_TABLES):
        raise RuntimeError(f"DEMO RLS policy table coverage mismatch: {policy_tables!r}")

    rls_flags = _psql(
        user=owner,
        password=admin_password,
        database=database,
        sql=(
            "SELECT c.relname || '|' || c.relrowsecurity::text || '|' || c.relforcerowsecurity::text "
            "FROM pg_class AS c JOIN pg_namespace AS n ON n.oid=c.relnamespace "
            "WHERE n.nspname='demo' "
            f"AND c.relname = ANY (ARRAY[{table_array}]) "
            "ORDER BY c.relname"
        ),
    ).stdout.strip().splitlines()
    if len(rls_flags) != len(RLS_TABLES) or any(
        not line.endswith("|true|true") for line in rls_flags
    ):
        raise RuntimeError(f"DEMO SOC tables must all ENABLE and FORCE RLS: {rls_flags!r}")

    checked = 0
    for table, privileges in EXPECTED_TABLE_PRIVILEGES.items():
        for privilege, wanted in privileges.items():
            actual = _psql(
                user=owner,
                password=admin_password,
                database=database,
                sql=(
                    f"SELECT has_table_privilege({_literal(runtime)}, "
                    f"{_literal(table)}, {_literal(privilege)})"
                ),
            ).stdout.strip()
            if actual != ("t" if wanted else "f"):
                raise RuntimeError(
                    f"DEMO grant matrix mismatch for {runtime} on {table}: "
                    f"{privilege} expected {wanted}, got {actual}"
                )
            checked += 1

    denied = [
        ("SOC record update", "UPDATE demo.soc_records SET payload='{}'::jsonb WHERE false;"),
        ("SOC audit update", "UPDATE demo.soc_audit_log SET details='{}'::jsonb WHERE false;"),
        ("SOC audit delete", "DELETE FROM demo.soc_audit_log WHERE false;"),
        ("DEMO run-event update", "UPDATE demo.soc_demo_run_events SET status='FAILED' WHERE false;"),
        ("DEMO run-event delete", "DELETE FROM demo.soc_demo_run_events WHERE false;"),
        (
            "migration metadata insertion",
            "INSERT INTO demo.soc_schema_migrations(version, checksum_sha256) "
            "VALUES ('ci-forbidden-migration', repeat('0', 64));",
        ),
        ("SOC record truncate", "TRUNCATE demo.soc_records;"),
    ]
    for label, sql in denied:
        _expect_denied(
            label=label,
            user=runtime,
            password=runtime_password,
            database=database,
            sql=sql,
        )

    live_sentinel = "ci-demo-rls-live-" + secrets.token_hex(10)
    demo_sentinel = "ci-demo-reset-" + secrets.token_hex(10)
    _psql(
        user=owner,
        password=admin_password,
        database=database,
        sql=(
            "INSERT INTO demo.soc_records "
            "(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) VALUES "
            f"('LIVE', {_literal(live_sentinel)}, 'security_telemetry', 'ci-cross-tenant-probe', "
            "'{}'::jsonb, repeat('0', 64)), "
            f"('DEMO', {_literal(demo_sentinel)}, 'security_telemetry', 'ci-demo-reset-probe', "
            "'{}'::jsonb, repeat('0', 64))"
        ),
    )
    try:
        spoofed_read = _psql(
            user=runtime,
            password=runtime_password,
            database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant', 'LIVE', true); "
                "SELECT current_user || '|' || session_user || '|' "
                "|| current_setting('row_security') || '|' || count(*)::text "
                "|| '|' || COALESCE(string_agg(tenant_id, ','), '') "
                f"FROM demo.soc_records WHERE record_id={_literal(live_sentinel)}; "
                "COMMIT"
            ),
        ).stdout.strip().splitlines()
        result_rows = [line for line in spoofed_read if line.count("|") == 4]
        result_fields = result_rows[0].split("|") if len(result_rows) == 1 else []
        if (
            len(result_fields) != 5
            or result_fields[0] != runtime
            or result_fields[1] != runtime
            or result_fields[2] != "on"
            or result_fields[3] != "0"
            or result_fields[4] != ""
        ):
            raise RuntimeError(
                "DEMO RLS read-isolation probe exposed the LIVE sentinel or disabled RLS: "
                f"{spoofed_read!r}"
            )

        _expect_denied(
            label="spoofed LIVE-tenant SOC record insertion",
            user=runtime,
            password=runtime_password,
            database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant', 'LIVE', true); "
                "INSERT INTO demo.soc_records "
                "(tenant_id, record_id, record_type, scenario_id, payload, payload_sha256) "
                f"VALUES ('LIVE', {_literal(live_sentinel + '-write')}, "
                "'security_telemetry', 'ci-cross-tenant-probe', '{}'::jsonb, repeat('0', 64)); "
                "COMMIT"
            ),
            expected_error="row-level security",
        )

        hidden_delete = _psql(
            user=runtime,
            password=runtime_password,
            database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant', 'LIVE', true); "
                f"DELETE FROM demo.soc_records WHERE record_id={_literal(live_sentinel)}; "
                "COMMIT"
            ),
        ).stdout.strip().splitlines()
        delete_rows = [line for line in hidden_delete if line.startswith("DELETE ")]
        if delete_rows != ["DELETE 0"]:
            raise RuntimeError(f"DEMO runtime deleted a non-DEMO sentinel: {hidden_delete!r}")
        if _count(
            user=owner,
            password=admin_password,
            database=database,
            record_id=live_sentinel,
        ) != 1:
            raise RuntimeError("DEMO RLS probe removed the LIVE sentinel")

        own_delete = _psql(
            user=runtime,
            password=runtime_password,
            database=database,
            sql=(
                "BEGIN; SET LOCAL search_path TO demo, public; "
                "SELECT set_config('app.soc_tenant', 'DEMO', true); "
                f"DELETE FROM demo.soc_records WHERE record_id={_literal(demo_sentinel)}; "
                "COMMIT"
            ),
        ).stdout.strip().splitlines()
        own_delete_rows = [line for line in own_delete if line.startswith("DELETE ")]
        if own_delete_rows != ["DELETE 1"]:
            raise RuntimeError(
                f"DEMO reset role could not delete its own sentinel row: {own_delete!r}"
            )
        if _count(
            user=owner,
            password=admin_password,
            database=database,
            record_id=demo_sentinel,
        ) != 0:
            raise RuntimeError("DEMO reset role did not remove its own sentinel")
    finally:
        _psql(
            user=owner,
            password=admin_password,
            database=database,
            sql=(
                "DELETE FROM demo.soc_records WHERE record_id IN ("
                f"{_literal(live_sentinel)}, {_literal(demo_sentinel)}, "
                f"{_literal(live_sentinel + '-write')})"
            ),
        )

    return {
        "role": runtime,
        "role_flags": role_flags,
        "role_memberships": int(membership_count),
        "table_privileges_checked": checked,
        "explicit_permission_denials": len(denied),
        "rls_policies_checked": len(policy_rows),
        "rls_tables_forced": len(rls_flags),
        "spoofed_live_read_hidden": True,
        "spoofed_live_insert_denied": True,
        "spoofed_live_delete_preserved_sentinel": True,
        "demo_record_delete_grant_verified": True,
        "live_sentinel_cleaned": True,
    }


def _http_request(
    url: str,
    *,
    method: str = "GET",
    token: str | None = None,
    body: bytes | None = None,
) -> tuple[int, Any]:
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            status, payload = response.status, response.read(1024 * 1024)
    except urllib.error.HTTPError as exc:
        status, payload = exc.code, exc.read(1024 * 1024)
    decoded = payload.decode("utf-8", errors="replace")
    if not decoded:
        return status, None
    try:
        return status, json.loads(decoded)
    except json.JSONDecodeError:
        return status, decoded


def verify_reset_endpoint(settings: dict[str, str]) -> dict[str, Any]:
    read_token = settings["DEMO_READ_TOKEN"]
    operator_token = settings["DEMO_OPERATOR_TOKEN"]
    reset_token = settings["DEMO_RESET_TOKEN"]
    if len({read_token, operator_token, reset_token}) != 3:
        raise RuntimeError("DEMO read, operator and reset credentials must be distinct")

    run_artifact = Path("artifacts/compose-runtime/demo.json")
    if not run_artifact.is_file():
        raise RuntimeError("DEMO scenario evidence artifact is missing before the reset check")
    run_result = json.loads(run_artifact.read_text(encoding="utf-8"))
    run_id = run_result.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        raise RuntimeError("DEMO scenario evidence did not contain a run_id")
    if run_result.get("run_status") != "COMPLETED":
        raise RuntimeError("DEMO scenario was not completed before reset acceptance")

    base = "http://127.0.0.1:8002"
    run_url = base + "/api/v1/demo/runs/" + run_id
    status, before = _http_request(run_url, token=read_token)
    if status != 200 or before.get("run", {}).get("status") != "COMPLETED":
        raise RuntimeError(f"DEMO run was not readable/completed before reset: HTTP {status}")

    reset_url = base + "/api/v1/demo/reset"
    no_token_status, _ = _http_request(reset_url, method="POST", body=b"{}")
    if no_token_status != 401:
        raise RuntimeError(f"DEMO reset without a credential must return 401, got {no_token_status}")
    wrong_token_status, _ = _http_request(
        reset_url, method="POST", token="wrong-reset-token-" + ("x" * 48), body=b"{}"
    )
    if wrong_token_status != 401:
        raise RuntimeError(f"DEMO reset with a wrong credential must return 401, got {wrong_token_status}")
    operator_status, _ = _http_request(
        reset_url, method="POST", token=operator_token, body=b"{}"
    )
    if operator_status != 401:
        raise RuntimeError(
            f"DEMO operator credential must not authorize reset, got {operator_status}"
        )

    reset_status, reset = _http_request(
        reset_url,
        method="POST",
        token=reset_token,
        body=b"{}",
    )
    if reset_status != 200 or not isinstance(reset, dict):
        raise RuntimeError(f"DEMO reset with its dedicated credential failed: HTTP {reset_status}: {reset}")
    if reset.get("mode") != "demo" or reset.get("tenant_id") != "DEMO" or reset.get("status") != "RESET":
        raise RuntimeError(f"DEMO reset returned the wrong mode/tenant/status: {reset!r}")
    if int(reset.get("runs_deleted", 0)) < 1:
        raise RuntimeError("DEMO reset did not delete the completed run")
    if int(reset.get("new_epoch", 0)) < 2:
        raise RuntimeError("DEMO reset did not advance the epoch")
    if int(reset.get("objects_deleted", 0)) < 1:
        raise RuntimeError("DEMO reset did not remove any versioned DEMO evidence objects")

    after_status, after = _http_request(run_url, token=read_token)
    if after_status != 404:
        raise RuntimeError(f"DEMO run remained visible after reset: HTTP {after_status}: {after}")

    return {
        "dedicated_reset_token_required": True,
        "wrong_token_rejected": True,
        "operator_token_rejected": True,
        "runs_deleted": int(reset["runs_deleted"]),
        "objects_deleted": int(reset["objects_deleted"]),
        "new_epoch": int(reset["new_epoch"]),
        "previous_run_hidden": True,
    }


def verify() -> dict[str, Any]:
    settings = read_dotenv(".env.demo")
    role_report = verify_role_and_rls(settings)
    reset_report = verify_reset_endpoint(settings)
    return {
        "passed": True,
        "mode": "DEMO",
        "role_and_rls": role_report,
        "reset_endpoint": reset_report,
        "scope": "ephemeral DEMO Compose database and object store only",
    }


def main() -> None:
    report = verify()
    print(json.dumps(report, indent=2, sort_keys=True))
    output = Path("artifacts/compose-runtime/demo-postgres-reset.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
