"""Verify LIVE PostgreSQL least privilege, fixed-tenant RLS and scratch restore.

This runs only against the disposable LIVE Compose stack created by the CI
workflow. It creates and removes one rolled-back-free RLS sentinel and one
scratch restore database; it never writes to the user's persistent deployment.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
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
        "public.live_tta_model_state": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False},
        "public.live_tta_candidates": {"SELECT": True, "INSERT": True, "UPDATE": True, "DELETE": False, "TRUNCATE": False},
        "public.live_tta_audit": {"SELECT": True, "INSERT": True, "UPDATE": False, "DELETE": False, "TRUNCATE": False},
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
        ("LIVE TTA audit mutation", "UPDATE public.live_tta_audit SET details='{}'::jsonb WHERE false;"),
        ("LIVE TTA audit deletion", "DELETE FROM public.live_tta_audit WHERE false;"),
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
        "public.live_token_revocations",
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
    revocation_fingerprint = (
        "SELECT md5(COALESCE(string_agg(to_jsonb(r)::text, E'\\n' "
        "ORDER BY to_jsonb(r)::text), '')) "
        "FROM public.live_token_revocations AS r"
    )
    query = (
        "SELECT " + " || '|' || ".join(counts)
        + f" || '|' || ({revocation_fingerprint})"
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



def _connection_url(settings: dict[str, str], database: str) -> str:
    from urllib.parse import quote

    user = quote(settings["LIVE_POSTGRES_USER"], safe="")
    password = quote(settings["LIVE_POSTGRES_PASSWORD"], safe="")
    return f"postgresql://{user}:{password}@127.0.0.1:5432/{database}"


def _generate_age_identity(age_keygen: str, identity_path: str) -> str:
    result = subprocess.run(
        [age_keygen, "-o", identity_path],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if result.returncode != 0:
        raise RuntimeError("age-keygen failed while creating an ephemeral CI identity")
    os.chmod(identity_path, 0o600)
    public_line = next(
        (
            line for line in open(identity_path, encoding="utf-8").read().splitlines()
            if line.startswith("# public key: ")
        ),
        None,
    )
    if public_line is None:
        raise RuntimeError("age-keygen did not write a public recipient")
    recipient = public_line.split(":", 1)[1].strip()
    if not recipient.startswith("age1"):
        raise RuntimeError("age-keygen returned an invalid public recipient")
    return recipient


def _run_backup_script(
    script: str,
    *,
    env: dict[str, str],
    timeout: int = 180,
    allow_failure: bool = False,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["bash", script],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )
    if not allow_failure and result.returncode != 0:
        detail = (result.stderr or result.stdout)[-1800:]
        raise RuntimeError(
            f"{os.path.basename(script)} failed with exit {result.returncode}: {detail}"
        )
    return result


def verify_encrypted_backup_scripts(settings: dict[str, str]) -> dict[str, Any]:
    """Exercise the repository's age backup scripts against the disposable LIVE Postgres service.

    pg_dump and pg_restore execute in the isolated Compose PostgreSQL container;
    only encrypted backup bytes and the ephemeral age identity exist on the runner.
    The decrypted stream is piped directly into pg_restore for a scratch database.
    """
    import shlex
    import tempfile
    from pathlib import Path

    if shutil.which("age") is None:
        raise RuntimeError("age must be installed for encrypted backup acceptance")
    age_keygen = shutil.which("age-keygen")
    if age_keygen is None:
        raise RuntimeError("age-keygen must be installed for encrypted backup acceptance")

    source_db = require_identifier(settings["LIVE_POSTGRES_DB"], "LIVE_POSTGRES_DB")
    owner = require_identifier(settings["LIVE_POSTGRES_USER"], "LIVE_POSTGRES_USER")
    password = settings["LIVE_POSTGRES_PASSWORD"]
    scratch_db = "c2w_age_restore_" + secrets.token_hex(6)
    scratch_created = False

    try:
        _container_command(
            ["createdb", "-w", "-h", "127.0.0.1", "-U", owner, scratch_db],
            password=password,
        )
        scratch_created = True

        repo_root = Path(__file__).resolve().parents[1]
        backup_script = str(repo_root / "scripts" / "backup_soc_database.sh")
        restore_script = str(repo_root / "scripts" / "restore_soc_database.sh")

        with tempfile.TemporaryDirectory(prefix="chain2wire-age-live-ci-") as temporary:
            root = Path(temporary)
            shim_dir = root / "bin"
            backup_dir = root / "backups"
            shim_dir.mkdir(mode=0o700)
            backup_dir.mkdir(mode=0o700)

            compose = shlex.join(COMPOSE)
            for tool in ("pg_dump", "pg_restore"):
                wrapper = shim_dir / tool
                wrapper_text = (
                    "#!/usr/bin/env bash\n"
                    "set -Eeuo pipefail\n"
                    f"exec {compose} exec -T -e PGPASSWORD live-postgres {tool} \"$@\"\n"
                )
                wrapper.write_text(wrapper_text, encoding="utf-8")
                wrapper.chmod(0o700)

            identity = root / "age-identity.txt"
            wrong_identity = root / "wrong-age-identity.txt"
            recipient = _generate_age_identity(age_keygen, str(identity))
            _generate_age_identity(age_keygen, str(wrong_identity))

            script_env = os.environ.copy()
            script_env.update(
                {
                    "SOC_MODE": "live",
                    "BACKUP_ENCRYPTION": "age",
                    "BACKUP_OUTPUT_DIR": str(backup_dir),
                    "AGE_RECIPIENT": recipient,
                    "PGPASSWORD": password,
                    "PATH": str(shim_dir) + os.pathsep + script_env.get("PATH", ""),
                }
            )
            script_env.pop("ALLOW_UNENCRYPTED_BACKUP", None)
            script_env.pop("AGE_IDENTITY_FILE", None)
            script_env.pop("BACKUP_FILE", None)
            script_env.pop("CONFIRM_RESTORE", None)

            # The pg_dump shim runs inside live-postgres, where the service DNS
            # name and database are reachable. The backup itself is encrypted
            # on the runner and is never materialised as plaintext.
            script_env["LIVE_MIGRATION_DATABASE_URL"] = _connection_url(
                settings, source_db
            )
            _run_backup_script(backup_script, env=script_env)
            encrypted_files = list(backup_dir.glob("*.dump.age"))
            if len(encrypted_files) != 1 or list(backup_dir.glob("*.dump")):
                raise RuntimeError(
                    "encrypted backup script did not publish exactly one ciphertext and no plaintext dump"
                )
            encrypted_file = encrypted_files[0]
            sidecar = Path(str(encrypted_file) + ".sha256")
            if not sidecar.is_file():
                raise RuntimeError("encrypted backup script did not publish its SHA-256 sidecar")
            actual_digest = hashlib.sha256(encrypted_file.read_bytes()).hexdigest()
            expected_digest = sidecar.read_text(encoding="utf-8").split()[0]
            if not re.fullmatch(r"[0-9a-f]{64}", expected_digest) or actual_digest != expected_digest:
                raise RuntimeError("encrypted PostgreSQL backup SHA-256 sidecar did not verify")
            if encrypted_file.stat().st_mode & 0o777 != 0o600:
                raise RuntimeError("encrypted PostgreSQL backup must be mode 0600")
            published_files = {item.name for item in backup_dir.iterdir()}
            if published_files != {encrypted_file.name, sidecar.name}:
                raise RuntimeError("backup script left an unexpected temporary or plaintext file")

            restore_env = script_env.copy()
            restore_env.update(
                {
                    "LIVE_MIGRATION_DATABASE_URL": _connection_url(
                        settings, scratch_db
                    ),
                    "BACKUP_FILE": str(encrypted_file),
                    "AGE_IDENTITY_FILE": str(wrong_identity),
                    "CONFIRM_RESTORE": "RESTORE-live",
                }
            )
            wrong_key = _run_backup_script(
                restore_script,
                env=restore_env,
                timeout=120,
                allow_failure=True,
            )
            if wrong_key.returncode == 0 or "Restore command completed" in wrong_key.stdout:
                raise RuntimeError("encrypted backup restore unexpectedly accepted the wrong age identity")

            empty_after_wrong_key = _psql(
                user=owner,
                password=password,
                database=scratch_db,
                sql=(
                    "SELECT CASE WHEN to_regclass('public.live_events') IS NULL "
                    "THEN 'absent' ELSE 'present' END || '|' || "
                    "CASE WHEN to_regclass('live.soc_records') IS NULL "
                    "THEN 'absent' ELSE 'present' END"
                ),
            ).stdout.strip()
            if empty_after_wrong_key != "absent|absent":
                raise RuntimeError(
                    "wrong-key restore left application tables in the scratch database"
                )

            # Restore with the matching identity. age decrypts to stdout and
            # pg_restore consumes stdin via Docker Compose; no plaintext dump
            # is written to the host filesystem.
            restore_env["AGE_IDENTITY_FILE"] = str(identity)
            restore_result = _run_backup_script(
                restore_script,
                env=restore_env,
                timeout=180,
            )
            source_snapshot = _database_snapshot(
                user=owner, password=password, database=source_db
            )
            restored_snapshot = _database_snapshot(
                user=owner, password=password, database=scratch_db
            )
            if source_snapshot != restored_snapshot:
                raise RuntimeError(
                    "age-encrypted PostgreSQL restore differs from the source table-count/audit-chain snapshot"
                )
            restore_succeeded = (
                "Restore command completed for SOC_MODE=live" in restore_result.stdout
            )
            if not restore_succeeded:
                raise RuntimeError("encrypted restore did not report successful completion")
            return {
                "encrypted_backup_sha256": actual_digest,
                "encrypted_file_mode": "0600",
                "plaintext_dump_published": False,
                "wrong_identity_rejected": True,
                "scratch_unchanged_after_wrong_identity": True,
                "matching_identity_restore_succeeded": restore_succeeded,
                "source_restore_snapshot_match": True,
                "snapshot_fields_checked": len(source_snapshot.split("|")),
            }
    finally:
        if scratch_created:
            _container_command(
                [
                    "dropdb", "-w", "-h", "127.0.0.1", "-U", owner,
                    "--if-exists", scratch_db,
                ],
                password=password,
                allow_failure=True,
            )



def main() -> None:
    settings = read_dotenv(".env.live")
    role_report = verify_role_and_rls(settings)
    restore_report = verify_scratch_database_restore(settings)
    encrypted_restore_report = verify_encrypted_backup_scripts(settings)
    print(json.dumps({
        "passed": True,
        "mode": "LIVE",
        "role_and_rls": role_report,
        "scratch_restore": restore_report,
        "encrypted_backup_restore": encrypted_restore_report,
        "scope": "ephemeral Compose database only; not off-host backup or disaster-recovery acceptance",
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
