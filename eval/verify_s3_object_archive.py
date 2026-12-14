"""End-to-end encrypted LIVE object archive/delete-marker/restore acceptance.

Runs only against the disposable LIVE Compose stack. The private age identity
is ephemeral and is removed at exit. The archive is a current-object snapshot,
not S3 version-history or off-host disaster recovery.
"""
from __future__ import annotations

import hashlib
import json
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from eval.verify_s3_object_restore import (
    COMPOSE,
    _place_delete_marker,
    _run_worker,
    validate_live_raw_reference,
)

_CONTAINER_TMP = "/tmp"


def _run(command: list[str], *, label: str, timeout: int = 120, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if not allow_failure and result.returncode != 0:
        detail = (result.stderr or result.stdout)[-1800:]
        raise RuntimeError(f"{label} failed (exit={result.returncode}): {detail}")
    return result


def _generate_identity(age_keygen: str, path: Path) -> str:
    _run([age_keygen, "-o", str(path)], label="age-keygen", timeout=20)
    path.chmod(0o600)
    public_line = next(
        (line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("# public key: ")),
        None,
    )
    if public_line is None:
        raise RuntimeError("age-keygen did not write a public recipient")
    recipient = public_line.split(":", 1)[1].strip()
    if not recipient.startswith("age1"):
        raise RuntimeError("age-keygen returned an invalid public recipient")
    return recipient


def _copy_into_container(container_id: str, source: Path, destination: str) -> None:
    # docker cp writes through the daemon's rootfs archive API and is rejected
    # for read-only containers even when the destination is a writable tmpfs.
    # Stream bytes into a process inside the container so writes land on /tmp.
    command = [
        "docker", "exec", "-i", container_id, "sh", "-c",
        "umask 077; cat > " + shlex.quote(destination),
    ]
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if process.stdin is None or process.stderr is None:
        process.kill()
        process.wait(timeout=15)
        raise RuntimeError("could not open the LIVE helper upload pipe")
    try:
        with source.open("rb") as source_stream:
            shutil.copyfileobj(source_stream, process.stdin, length=1024 * 1024)
        process.stdin.close()
        detail = process.stderr.read().decode("utf-8", errors="replace")
        return_code = process.wait(timeout=120)
    except Exception:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=15)
        raise
    if return_code != 0:
        raise RuntimeError(f"streaming {source.name} into LIVE archive helper failed: {detail[-1200:]}")
    name = Path(destination).name
    mode = "0500" if name == "age" else "0600"
    _run(
        ["docker", "exec", container_id, "chmod", mode, destination],
        label=f"set permissions on {name}",
    )


def _copy_from_container(container_id: str, source: str, destination: Path) -> None:
    # Stream from the helper to the runner; do not use the Docker rootfs copy API.
    with destination.open("wb") as output:
        process = subprocess.Popen(
            ["docker", "exec", container_id, "cat", source],
            stdout=output,
            stderr=subprocess.PIPE,
        )
        if process.stderr is None:
            process.kill()
            process.wait(timeout=15)
            raise RuntimeError("could not open the LIVE helper download pipe")
        detail = process.stderr.read().decode("utf-8", errors="replace")
        return_code = process.wait(timeout=120)
    if return_code != 0:
        destination.unlink(missing_ok=True)
        raise RuntimeError(f"streaming {Path(source).name} out of LIVE archive helper failed: {detail[-1200:]}")
    destination.chmod(0o600)


def _cli(container_id: str, operation: str, *arguments: str, expected_failure: bool = False) -> dict[str, Any] | str:
    command = [
        "docker", "exec", container_id,
        "env", "AGE_BINARY=" + _CONTAINER_TMP + "/age",
        "python", "-m", "services.live.object_backup", operation,
        *arguments,
    ]
    result = _run(
        command,
        label=f"LIVE encrypted object archive {operation}",
        timeout=240,
        allow_failure=expected_failure,
    )
    if expected_failure:
        if result.returncode == 0:
            raise RuntimeError("LIVE object archive unexpectedly accepted a wrong age identity")
        return result.stderr or result.stdout
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"LIVE object archive returned invalid JSON: {result.stdout[-1200:]}") from exc
    if not isinstance(report, dict) or report.get("passed") is not True:
        raise RuntimeError(f"LIVE object archive did not report success: {report!r}")
    return report


def verify() -> dict[str, Any]:
    evidence_path = Path("artifacts/compose-runtime/live.json")
    if not evidence_path.is_file():
        raise RuntimeError("LIVE runtime evidence is missing; run LIVE ingestion smoke first")
    live_evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    raw_object = live_evidence.get("raw_object")
    if not isinstance(raw_object, dict):
        raise RuntimeError("LIVE runtime evidence has no raw object reference")

    settings: dict[str, str] = {}
    for line in Path(".env.live").read_text(encoding="utf-8").splitlines():
        if line and not line.lstrip().startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            settings[key] = value
    raw_bucket = settings.get("LIVE_RAW_BUCKET", "chain2wire-live-raw")
    max_bytes = int(settings.get("LIVE_MAX_UPLOAD_BYTES", "10485760"))
    raw_key, sha256, size_bytes = validate_live_raw_reference(
        raw_object,
        expected_bucket=raw_bucket,
        max_bytes=max_bytes,
    )

    age = shutil.which("age")
    keygen = shutil.which("age-keygen")
    if not age or not keygen:
        raise RuntimeError("real age and age-keygen are required for LIVE object archive acceptance")
    archive_compose = [*COMPOSE, "--profile", "object-backup"]
    _run(
        [*archive_compose, "up", "-d", "--build", "live-object-archive"],
        label="start the optional isolated LIVE object archive helper",
        timeout=600,
    )
    compose_ps = _run(
        [*archive_compose, "ps", "-q", "live-object-archive"],
        label="locate LIVE object archive helper",
    )
    container_id = compose_ps.stdout.strip()
    if not container_id:
        raise RuntimeError("LIVE object archive helper container ID is unavailable")

    with tempfile.TemporaryDirectory(prefix="chain2wire-live-object-archive-") as directory:
        root = Path(directory)
        identity = root / "live-archive-identity.txt"
        wrong_identity = root / "wrong-archive-identity.txt"
        recipient = _generate_identity(keygen, identity)
        _generate_identity(keygen, wrong_identity)

        # /tmp is an existing writable tmpfs in the dedicated helper container.
        _run(
            ["docker", "exec", container_id, "test", "-d", _CONTAINER_TMP],
            label="verify LIVE object archive temporary filesystem",
        )
        try:
            _copy_into_container(container_id, Path(age), _CONTAINER_TMP + "/age")
            _copy_into_container(container_id, identity, _CONTAINER_TMP + "/identity.txt")
            archive_inside = _CONTAINER_TMP + "/live-objects.tar.gz.age"
            backup_report = _cli(
                container_id,
                "backup",
                "--recipient", recipient,
                "--output", archive_inside,
            )
            if backup_report.get("raw_objects", 0) < 1:
                raise RuntimeError("LIVE object archive did not include the expected raw-object prefix")

            archive_host = root / "live-objects.tar.gz.age"
            sidecar_host = root / "live-objects.tar.gz.age.sha256"
            _copy_from_container(container_id, archive_inside, archive_host)
            _copy_from_container(container_id, archive_inside + ".sha256", sidecar_host)
            encrypted_sha = hashlib.sha256(archive_host.read_bytes()).hexdigest()
            sidecar = sidecar_host.read_text(encoding="ascii").split()
            if len(sidecar) != 2 or sidecar[0] != encrypted_sha or sidecar[1] != archive_host.name:
                raise RuntimeError("LIVE object archive ciphertext checksum sidecar did not verify")
            if archive_host.stat().st_mode & 0o777 != 0o600:
                raise RuntimeError("LIVE object archive ciphertext must be mode 0600")

            _copy_into_container(container_id, wrong_identity, _CONTAINER_TMP + "/wrong-identity.txt")
            _copy_into_container(container_id, archive_host, archive_inside)
            _copy_into_container(container_id, sidecar_host, archive_inside + ".sha256")
            _place_delete_marker(raw_key)

            # A wrong identity must fail during the no-write preflight pass.
            wrong_key_error = _cli(
                container_id,
                "restore",
                "--backup", archive_inside,
                "--identity", _CONTAINER_TMP + "/wrong-identity.txt",
                expected_failure=True,
            )
            if "age decryption/authentication failed" not in str(wrong_key_error):
                raise RuntimeError("wrong-identity rejection did not originate from age authentication")
            try:
                _run_worker("backup", raw_key, None, sha256, size_bytes)
            except RuntimeError as exc:
                if "forensic object is missing from the configured LIVE bucket" not in str(exc):
                    raise RuntimeError(
                        "wrong-key probe failed for a reason other than the raw object remaining deleted"
                    ) from exc
            else:
                raise RuntimeError("wrong-key restore unexpectedly recreated the deleted LIVE raw object")

            _cli(
                container_id,
                "restore",
                "--backup", archive_inside,
                "--identity", _CONTAINER_TMP + "/identity.txt",
            )
            # The application-role worker re-reads the restored raw object and
            # checks its actual bytes; it also exercises content-addressed reuse.
            restored_probe = _run_worker("backup", raw_key, None, sha256, size_bytes)
            if (
                restored_probe.get("source_bytes_verified") is not True
                or restored_probe.get("sha256") != sha256
                or restored_probe.get("size_bytes") != size_bytes
            ):
                raise RuntimeError("LIVE object archive did not restore the original content-addressed raw object")

            report = {
                "passed": True,
                "mode": "LIVE",
                "encrypted_archive_sha256": encrypted_sha,
                "encrypted_archive_bytes": archive_host.stat().st_size,
                "source_object_key": raw_key,
                "source_object_sha256": sha256,
                "source_object_size_bytes": size_bytes,
                "wrong_identity_rejected_before_restore": True,
                "correct_identity_restored_original_object": True,
                "restored_object_reverified_by_live_application_role": True,
                "semantics": (
                    "currently-visible LIVE raw/evidence content snapshot; additive restore; "
                    "does not preserve S3 version IDs, delete-marker history, hidden/deleted keys, "
                    "Kafka offsets or external/off-host copies"
                ),
            }
            output = Path("artifacts/compose-runtime/live-s3-archive-restore.json")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps(report, indent=2, sort_keys=True))
            return report
        finally:
            temporary_files = [
                _CONTAINER_TMP + "/age",
                _CONTAINER_TMP + "/identity.txt",
                _CONTAINER_TMP + "/wrong-identity.txt",
                _CONTAINER_TMP + "/live-objects.tar.gz.age",
                _CONTAINER_TMP + "/live-objects.tar.gz.age.sha256",
            ]
            _run(
                ["docker", "exec", container_id, "rm", "-f", *temporary_files],
                label="remove ephemeral LIVE object archive files",
                allow_failure=True,
            )


def main() -> None:
    report = verify()
    if report.get("passed") is not True:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
