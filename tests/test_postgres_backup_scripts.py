from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
BACKUP_SCRIPT = ROOT / "scripts" / "backup_soc_database.sh"
RESTORE_SCRIPT = ROOT / "scripts" / "restore_soc_database.sh"
DUMP_BYTES = b"synthetic-custom-format-postgres-dump\n"


def _fake_commands(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    commands = {
        "pg_dump": """#!/bin/sh
set -eu
if [ "${FAKE_PG_DUMP_FAIL:-0}" = "1" ]; then
  echo "synthetic pg_dump failure" >&2
  exit 7
fi
printf '%s\\n' 'synthetic-custom-format-postgres-dump'
""",
        "age": """#!/bin/sh
set -eu
mode="$1"
shift
case "$mode" in
  --encrypt)
    [ "$1" = "--recipient" ]
    recipient="$2"
    [ "$recipient" = "age1syntheticrecipient" ]
    printf '%s\\n' 'FAKE-AGE-CIPHERTEXT'
    base64 | tr -d '\\n'
    printf '\\n'
    ;;
  --decrypt)
    [ "$1" = "--identity" ]
    identity="$2"
    shift 2
    input="$1"
    [ -r "$identity" ]
    [ -f "$input" ]
    if [ "${FAKE_AGE_FAIL_DECRYPT:-0}" = "1" ]; then
      echo "synthetic age authentication failure" >&2
      exit 9
    fi
    {
      IFS= read -r marker
      [ "$marker" = "FAKE-AGE-CIPHERTEXT" ]
      base64 -d
    } < "$input"
    ;;
  *)
    echo "unexpected fake age invocation" >&2
    exit 64
    ;;
esac
""",
        "pg_restore": """#!/bin/sh
set -eu
: "${RESTORE_CAPTURE:?RESTORE_CAPTURE required}"
: "${RESTORE_ARGS_CAPTURE:?RESTORE_ARGS_CAPTURE required}"
printf '%s\\n' "$@" > "$RESTORE_ARGS_CAPTURE"
archive=""
for arg in "$@"; do
  case "$arg" in
    --*) ;;
    *) if [ -f "$arg" ]; then archive="$arg"; fi ;;
  esac
done
if [ "${FAKE_PG_RESTORE_FAIL:-0}" = "1" ]; then
  echo "synthetic pg_restore failure" >&2
  exit 10
fi
if [ -n "$archive" ]; then
  cat "$archive" > "$RESTORE_CAPTURE"
else
  # PostgreSQL pg_restore reads stdin when no archive filename is supplied.
  cat > "$RESTORE_CAPTURE"
fi
""",
    }
    for name, body in commands.items():
        path = bin_dir / name
        path.write_text(body, encoding="utf-8")
        path.chmod(0o700)
    return bin_dir


def _environment(tmp_path: Path, bin_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "PATH": f"{bin_dir}:{env.get('PATH', '/usr/bin:/bin')}",
            "SOC_MODE": "live",
            "LIVE_MIGRATION_DATABASE_URL": "postgresql://synthetic-live-db",
            "BACKUP_OUTPUT_DIR": str(tmp_path / "backups"),
            "AGE_RECIPIENT": "age1syntheticrecipient",
            "RESTORE_CAPTURE": str(tmp_path / "restored.dump"),
            "RESTORE_ARGS_CAPTURE": str(tmp_path / "pg-restore-args.txt"),
        }
    )
    return env


def _run(script: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(script)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_encrypted_postgres_backup_and_streaming_transactional_restore(tmp_path: Path):
    bin_dir = _fake_commands(tmp_path)
    env = _environment(tmp_path, bin_dir)

    backup = _run(BACKUP_SCRIPT, env)

    assert backup.returncode == 0, backup.stderr
    assert "age-encrypted PostgreSQL backup" in backup.stdout
    output_dir = Path(env["BACKUP_OUTPUT_DIR"])
    backup_files = list(output_dir.iterdir())
    encrypted = next(path for path in backup_files if path.name.endswith(".dump.age"))
    sidecar = Path(str(encrypted) + ".sha256")
    assert sidecar.is_file()
    assert not list(output_dir.glob("*.dump"))
    assert not list(output_dir.glob(".chain2wire-*"))
    assert encrypted.read_bytes().startswith(b"FAKE-AGE-CIPHERTEXT\n")
    assert b"synthetic-custom-format-postgres-dump" not in encrypted.read_bytes()
    assert encrypted.stat().st_mode & 0o777 == 0o600
    assert sidecar.stat().st_mode & 0o777 == 0o600
    check = subprocess.run(
        ["sha256sum", "--check", sidecar.name],
        cwd=output_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    assert check.returncode == 0, check.stderr

    identity = tmp_path / "backup-identity.txt"
    identity.write_text("AGE-SECRET-KEY-1SYNTHETIC-TEST-ONLY\n", encoding="utf-8")
    identity.chmod(0o600)
    env.update(
        {
            "BACKUP_FILE": str(encrypted),
            "AGE_IDENTITY_FILE": str(identity),
            "CONFIRM_RESTORE": "RESTORE-live",
        }
    )
    restored = _run(RESTORE_SCRIPT, env)

    assert restored.returncode == 0, restored.stderr
    assert "Restore command completed for SOC_MODE=live" in restored.stdout
    assert Path(env["RESTORE_CAPTURE"]).read_bytes() == DUMP_BYTES
    restore_args = Path(env["RESTORE_ARGS_CAPTURE"]).read_text(encoding="utf-8").splitlines()
    assert "--single-transaction" in restore_args
    assert "--exit-on-error" in restore_args
    assert "--dbname=postgresql://synthetic-live-db" in restore_args
    # Encrypted archives are streamed to pg_restore stdin; no filename is passed.
    assert "-" not in restore_args
    assert restore_args[-1] == "--dbname=postgresql://synthetic-live-db"



def test_real_age_cli_encrypts_decrypts_and_rejects_wrong_identity(tmp_path: Path):
    age_binary = shutil.which("age")
    keygen_binary = shutil.which("age-keygen")
    if age_binary is None or keygen_binary is None:
        pytest.skip("real age and age-keygen binaries are not installed")

    bin_dir = _fake_commands(tmp_path)
    # Keep the synthetic pg_dump/pg_restore executables, but use the real age
    # binary rather than the fake command used by shell-contract tests.
    (bin_dir / "age").unlink()
    env = _environment(tmp_path, bin_dir)
    identity = tmp_path / "ephemeral-ci-age-identity.txt"
    generated = subprocess.run(
        [keygen_binary, "-o", str(identity)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert generated.returncode == 0, generated.stderr
    identity.chmod(0o600)
    public_line = next(
        (line for line in identity.read_text(encoding="utf-8").splitlines()
         if line.startswith("# public key: ")),
        None,
    )
    assert public_line is not None
    env["AGE_RECIPIENT"] = public_line.split(":", 1)[1].strip()

    backup = _run(BACKUP_SCRIPT, env)
    assert backup.returncode == 0, backup.stderr
    encrypted = next(
        path for path in Path(env["BACKUP_OUTPUT_DIR"]).iterdir()
        if path.name.endswith(".dump.age")
    )
    ciphertext = encrypted.read_bytes()
    assert ciphertext.startswith(b"age-encryption.org/v1\n")
    assert DUMP_BYTES not in ciphertext

    wrong_identity = tmp_path / "wrong-ephemeral-ci-age-identity.txt"
    wrong_generated = subprocess.run(
        [keygen_binary, "-o", str(wrong_identity)],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    assert wrong_generated.returncode == 0, wrong_generated.stderr
    wrong_identity.chmod(0o600)

    env.update(
        {
            "BACKUP_FILE": str(encrypted),
            "AGE_IDENTITY_FILE": str(wrong_identity),
            "CONFIRM_RESTORE": "RESTORE-live",
        }
    )
    wrong_key_restore = _run(RESTORE_SCRIPT, env)
    assert wrong_key_restore.returncode != 0
    assert "Restore command completed" not in wrong_key_restore.stdout
    assert Path(env["RESTORE_CAPTURE"]).read_bytes() == b""

    # The correct identity must restore the exact original archive bytes.
    Path(env["RESTORE_CAPTURE"]).unlink()
    env["AGE_IDENTITY_FILE"] = str(identity)
    restored = _run(RESTORE_SCRIPT, env)
    assert restored.returncode == 0, restored.stderr
    assert "Restore command completed for SOC_MODE=live" in restored.stdout
    assert Path(env["RESTORE_CAPTURE"]).read_bytes() == DUMP_BYTES


def test_plaintext_backup_and_restore_require_two_explicit_opt_ins(tmp_path: Path):
    bin_dir = _fake_commands(tmp_path)
    env = _environment(tmp_path, bin_dir)
    env["BACKUP_ENCRYPTION"] = "none"

    denied_backup = _run(BACKUP_SCRIPT, env)
    assert denied_backup.returncode != 0
    assert "Unencrypted backups are disabled" in denied_backup.stderr
    assert not Path(env["BACKUP_OUTPUT_DIR"]).exists()

    env["ALLOW_UNENCRYPTED_BACKUP"] = "1"
    backup = _run(BACKUP_SCRIPT, env)
    assert backup.returncode == 0, backup.stderr
    output_dir = Path(env["BACKUP_OUTPUT_DIR"])
    plain = next(path for path in output_dir.iterdir() if path.name.endswith(".dump"))
    assert plain.read_bytes() == DUMP_BYTES
    assert Path(str(plain) + ".sha256").is_file()

    env.update(
        {
            "BACKUP_FILE": str(plain),
            "CONFIRM_RESTORE": "RESTORE-live",
        }
    )
    env.pop("AGE_IDENTITY_FILE", None)
    env.pop("ALLOW_UNENCRYPTED_BACKUP", None)
    denied_restore = _run(RESTORE_SCRIPT, env)
    assert denied_restore.returncode != 0
    assert "Refusing an unencrypted backup" in denied_restore.stderr
    assert not Path(env["RESTORE_CAPTURE"]).exists()

    env["ALLOW_UNENCRYPTED_BACKUP"] = "1"
    restored = _run(RESTORE_SCRIPT, env)
    assert restored.returncode == 0, restored.stderr
    assert Path(env["RESTORE_CAPTURE"]).read_bytes() == DUMP_BYTES


def test_pg_dump_pipeline_failure_does_not_publish_a_backup(tmp_path: Path):
    bin_dir = _fake_commands(tmp_path)
    env = _environment(tmp_path, bin_dir)
    env["FAKE_PG_DUMP_FAIL"] = "1"

    result = _run(BACKUP_SCRIPT, env)

    assert result.returncode != 0
    output_dir = Path(env["BACKUP_OUTPUT_DIR"])
    assert not output_dir.exists() or list(output_dir.iterdir()) == []


def test_encrypted_restore_fails_closed_on_bad_checksum_or_age_authentication(tmp_path: Path):
    bin_dir = _fake_commands(tmp_path)
    env = _environment(tmp_path, bin_dir)
    identity = tmp_path / "backup-identity.txt"
    identity.write_text("AGE-SECRET-KEY-1SYNTHETIC-TEST-ONLY\n", encoding="utf-8")
    identity.chmod(0o600)
    env.update(
        {
            "AGE_IDENTITY_FILE": str(identity),
            "CONFIRM_RESTORE": "RESTORE-live",
        }
    )

    backup = _run(BACKUP_SCRIPT, env)
    assert backup.returncode == 0, backup.stderr
    encrypted = next(
        path for path in Path(env["BACKUP_OUTPUT_DIR"]).iterdir()
        if path.name.endswith(".dump.age")
    )
    env["BACKUP_FILE"] = str(encrypted)

    encrypted.write_bytes(encrypted.read_bytes() + b"tampered")
    bad_checksum = _run(RESTORE_SCRIPT, env)
    assert bad_checksum.returncode != 0
    assert "FAILED" in bad_checksum.stdout
    assert not Path(env["RESTORE_CAPTURE"]).exists()

    # Recreate a valid backup, then force the age mock to report an
    # authentication failure. The shell pipeline must still fail even though
    # pg_restore itself can read the empty pipe.
    encrypted.unlink()
    Path(str(encrypted) + ".sha256").unlink()
    backup = _run(BACKUP_SCRIPT, env)
    assert backup.returncode == 0, backup.stderr
    encrypted = next(
        path for path in Path(env["BACKUP_OUTPUT_DIR"]).iterdir()
        if path.name.endswith(".dump.age")
    )
    env["BACKUP_FILE"] = str(encrypted)
    env["FAKE_AGE_FAIL_DECRYPT"] = "1"
    failed_decrypt = _run(RESTORE_SCRIPT, env)
    assert failed_decrypt.returncode != 0
