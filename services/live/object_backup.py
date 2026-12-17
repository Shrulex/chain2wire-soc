"""Encrypted, bounded export/restore of the currently visible LIVE S3 objects.

The archive is a content snapshot, not an S3 version-history export. Objects
hidden by delete markers are not listed and are not resurrected on restore.
Restore is additive: it creates missing canonical objects and never deletes or
overwrites an existing object. The complete authenticated age stream is
validated before the first destination write.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO
from uuid import uuid4

logger = logging.getLogger(__name__)

SCHEMA = "chain2wire-live-object-archive/v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
_RAW_PREFIX = "LIVE/raw/sha256/"
_EVIDENCE_PREFIX = "LIVE/evidence/sha256/"
_CHUNK = 1024 * 1024
_MANIFEST_MAX = 32 * 1024 * 1024


class ObjectArchiveError(RuntimeError):
    """The object archive is invalid, unauthenticated, or unsafe to apply."""


class _HashingReader:
    def __init__(self, body: Any, *, expected_size: int) -> None:
        self.body = body
        self.expected_size = expected_size
        self.bytes_read = 0
        self.digest = hashlib.sha256()

    def read(self, size: int = -1) -> bytes:
        if self.bytes_read >= self.expected_size:
            return b""
        if size is None or size < 0:
            size = _CHUNK
        target = min(size, self.expected_size - self.bytes_read)
        chunks: list[bytes] = []
        collected = 0
        while collected < target:
            part = self.body.read(target - collected)
            if not part:
                break
            chunks.append(part)
            collected += len(part)
        data = b"".join(chunks)
        self.bytes_read += len(data)
        self.digest.update(data)
        return data

    def verify(self, expected_sha256: str) -> None:
        if self.bytes_read != self.expected_size:
            raise ObjectArchiveError("S3 object stream ended before its declared ContentLength")
        if self.digest.hexdigest() != expected_sha256:
            raise ObjectArchiveError("S3 object bytes do not match their content-addressed SHA-256 key")


class LiveObjectArchive:
    def __init__(
        self,
        client: Any,
        *,
        raw_bucket: str,
        evidence_bucket: str,
        age_binary: str = "age",
        max_objects: int = 50_000,
        max_object_bytes: int = 512 * 1024 * 1024,
        max_total_bytes: int = 20 * 1024 * 1024 * 1024,
        max_archive_bytes: int = 22 * 1024 * 1024 * 1024,
    ) -> None:
        if not _BUCKET.fullmatch(raw_bucket) or not _BUCKET.fullmatch(evidence_bucket):
            raise ValueError("LIVE object archive bucket names must be valid S3 bucket names")
        if raw_bucket == evidence_bucket:
            raise ValueError("LIVE raw and evidence buckets must be distinct")
        if not 1 <= max_objects <= 100_000:
            raise ValueError("max_objects must be between 1 and 100000")
        if not 1 <= max_object_bytes <= 2 * 1024 * 1024 * 1024:
            raise ValueError("max_object_bytes is outside the supported safety bound")
        if not 1 <= max_total_bytes <= 100 * 1024 * 1024 * 1024:
            raise ValueError("max_total_bytes is outside the supported safety bound")
        if max_archive_bytes < max_total_bytes:
            raise ValueError("max_archive_bytes must be at least max_total_bytes")
        self.client = client
        self.raw_bucket = raw_bucket
        self.evidence_bucket = evidence_bucket
        self.age_binary = age_binary
        self.max_objects = max_objects
        self.max_object_bytes = max_object_bytes
        self.max_total_bytes = max_total_bytes
        self.max_archive_bytes = max_archive_bytes

    @staticmethod
    def _role_for_key(bucket: str, key: str, raw_bucket: str, evidence_bucket: str) -> tuple[str, str] | None:
        if bucket == raw_bucket:
            role, prefix = "raw", _RAW_PREFIX
        elif bucket == evidence_bucket:
            role, prefix = "evidence", _EVIDENCE_PREFIX
        else:
            return None
        if not key.startswith(prefix):
            return None
        remainder = key[len(prefix):]
        parts = remainder.split("/")
        if len(parts) != 2:
            raise ObjectArchiveError("S3 object key is not a canonical LIVE content-addressed path")
        shard, digest = parts
        if not _SHA256.fullmatch(digest) or shard != digest[:2]:
            raise ObjectArchiveError("S3 object key does not contain a canonical SHA-256 digest")
        return role, digest

    def _list_manifest_entries(self) -> tuple[list[dict[str, Any]], int]:
        entries: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        total_bytes = 0
        for bucket, role, prefix in (
            (self.raw_bucket, "raw", _RAW_PREFIX),
            (self.evidence_bucket, "evidence", _EVIDENCE_PREFIX),
        ):
            token: str | None = None
            while True:
                args: dict[str, Any] = {"Bucket": bucket, "Prefix": prefix, "MaxKeys": 1000}
                if token:
                    args["ContinuationToken"] = token
                page = self.client.list_objects_v2(**args)
                objects = page.get("Contents", [])
                for item in objects:
                    key = item.get("Key")
                    if not isinstance(key, str):
                        raise ObjectArchiveError("S3 listing returned an object without a key")
                    role_check = self._role_for_key(bucket, key, self.raw_bucket, self.evidence_bucket)
                    if role_check is None or role_check[0] != role:
                        raise ObjectArchiveError("S3 listing escaped its configured LIVE prefix")
                    digest = role_check[1]
                    identity = (bucket, key)
                    if identity in seen:
                        raise ObjectArchiveError("S3 listing returned a duplicate object key")
                    seen.add(identity)
                    if len(entries) >= self.max_objects:
                        raise ObjectArchiveError("LIVE object archive exceeds the configured object-count limit")

                    head = self.client.head_object(Bucket=bucket, Key=key)
                    size = head.get("ContentLength")
                    if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= self.max_object_bytes:
                        raise ObjectArchiveError("LIVE object size is outside the configured per-object bound")
                    if int(item.get("Size", -1)) != size:
                        raise ObjectArchiveError("S3 listing and object metadata disagree on object size")
                    metadata = {str(name).lower(): str(value) for name, value in head.get("Metadata", {}).items()}
                    if metadata.get("tenant") != "LIVE" or metadata.get("sha256") != digest:
                        raise ObjectArchiveError("S3 object metadata is not bound to LIVE and its SHA-256 key")
                    expected_sse = os.getenv("LIVE_S3_SERVER_SIDE_ENCRYPTION", "none").strip()
                    if expected_sse in {"AES256", "aws:kms"} and head.get("ServerSideEncryption") != expected_sse:
                        raise ObjectArchiveError("S3 object does not have the configured server-side encryption")
                    if expected_sse == "aws:kms" and os.getenv("LIVE_S3_KMS_KEY_ID", "").strip():
                        if head.get("SSEKMSKeyId") != os.getenv("LIVE_S3_KMS_KEY_ID", "").strip():
                            raise ObjectArchiveError("S3 object does not use the configured LIVE KMS key")
                    content_type = str(head.get("ContentType") or "application/octet-stream")
                    if not content_type or len(content_type) > 256 or any(ch in content_type for ch in "\r\n"):
                        raise ObjectArchiveError("S3 object ContentType is invalid")
                    total_bytes += size
                    if total_bytes > self.max_total_bytes:
                        raise ObjectArchiveError("LIVE object archive exceeds the configured total-byte limit")
                    entries.append(
                        {
                            "role": role,
                            "bucket": bucket,
                            "key": key,
                            "size_bytes": size,
                            "sha256": digest,
                            "content_type": content_type,
                        }
                    )

                if not page.get("IsTruncated"):
                    break
                next_token = page.get("NextContinuationToken")
                if not isinstance(next_token, str) or not next_token or next_token == token:
                    raise ObjectArchiveError("S3 returned an invalid continuation token")
                token = next_token

        entries.sort(key=lambda entry: (entry["role"], entry["key"]))
        for index, entry in enumerate(entries):
            entry["archive_member"] = f"objects/{index:08d}.bin"
        return entries, total_bytes

    def _manifest(self, entries: list[dict[str, Any]], total_bytes: int) -> bytes:
        value = {
            "schema": SCHEMA,
            "mode": "LIVE",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "raw_bucket": self.raw_bucket,
            "evidence_bucket": self.evidence_bucket,
            "object_count": len(entries),
            "total_bytes": total_bytes,
            "entries": entries,
            "semantics": {
                "snapshot": "currently-visible objects under canonical LIVE raw/evidence SHA-256 prefixes",
                "deleted_objects": "keys hidden by S3 delete markers are not included",
                "versions": "S3 version IDs and delete-marker history are not preserved",
                "restore": "additive; missing objects are recreated and existing objects are verified but never overwritten or deleted",
            },
        }
        content = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if len(content) > _MANIFEST_MAX:
            raise ObjectArchiveError("LIVE object archive manifest exceeds its size limit")
        return content

    def backup(self, *, recipient: str, output_path: str | Path) -> dict[str, Any]:
        if not isinstance(recipient, str) or not recipient.startswith("age1") or len(recipient) > 128:
            raise ValueError("AGE recipient must be a valid age1 public recipient")
        age = shutil.which(self.age_binary) or (self.age_binary if Path(self.age_binary).is_file() else None)
        if not age:
            raise RuntimeError("age CLI is required for encrypted LIVE object archives")
        output = Path(output_path).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        sidecar_path = Path(str(output) + ".sha256")
        if output.exists() or output.is_symlink() or sidecar_path.exists() or sidecar_path.is_symlink():
            raise FileExistsError("refusing to overwrite an existing LIVE object archive or checksum")
        entries, total_bytes = self._list_manifest_entries()
        manifest = self._manifest(entries, total_bytes)

        fd, temporary_name = tempfile.mkstemp(prefix=".live-object-archive-", suffix=".tmp", dir=output.parent)
        os.fchmod(fd, 0o600)
        temp_path = Path(temporary_name)
        published_archive = False
        published_sidecar = False
        stderr_file = tempfile.TemporaryFile()
        try:
            with os.fdopen(fd, "wb") as encrypted_output:
                process = subprocess.Popen(
                    [str(age), "--encrypt", "--recipient", recipient],
                    stdin=subprocess.PIPE,
                    stdout=encrypted_output,
                    stderr=stderr_file,
                )
                assert process.stdin is not None
                try:
                    with tarfile.open(fileobj=process.stdin, mode="w|gz") as archive:
                        info = tarfile.TarInfo("manifest.json")
                        info.size = len(manifest)
                        info.mode = 0o600
                        info.mtime = 0
                        archive.addfile(info, io.BytesIO(manifest))
                        for entry in entries:
                            response = self.client.get_object(Bucket=entry["bucket"], Key=entry["key"])
                            body = response.get("Body")
                            if body is None or not hasattr(body, "read"):
                                raise ObjectArchiveError("S3 returned no readable object body")
                            reader = _HashingReader(body, expected_size=entry["size_bytes"])
                            info = tarfile.TarInfo(entry["archive_member"])
                            info.size = entry["size_bytes"]
                            info.mode = 0o600
                            info.mtime = 0
                            try:
                                archive.addfile(info, reader)
                                reader.verify(entry["sha256"])
                            finally:
                                close = getattr(body, "close", None)
                                if callable(close):
                                    close()
                    process.stdin.close()
                except Exception:
                    try:
                        process.stdin.close()
                    except Exception as close_exc:
                        logger.warning("could not close age encryptor stdin during failure cleanup (%s)", type(close_exc).__name__)
                    process.kill()
                    process.wait(timeout=15)
                    raise
                return_code = process.wait(timeout=600)
                if return_code != 0:
                    stderr_file.seek(0)
                    detail = stderr_file.read(2048).decode("utf-8", errors="replace")
                    raise ObjectArchiveError(f"age encryption failed: {detail[-1000:]}")
                encrypted_output.flush()
                os.fsync(encrypted_output.fileno())

            archive_size = temp_path.stat().st_size
            if archive_size < 1 or archive_size > self.max_archive_bytes:
                raise ObjectArchiveError("encrypted LIVE object archive is outside the configured size bound")
            digest = _sha256_file(temp_path)
            sidecar_temp = temp_path.with_suffix(temp_path.suffix + ".sha256")
            sidecar_temp.write_text(f"{digest}  {output.name}\n", encoding="ascii")
            os.chmod(sidecar_temp, 0o600)
            os.link(temp_path, output)
            published_archive = True
            os.link(sidecar_temp, Path(str(output) + ".sha256"))
            published_sidecar = True
            return {
                "passed": True,
                "mode": "LIVE",
                "archive": str(output),
                "sha256": digest,
                "encrypted_bytes": archive_size,
                "object_count": len(entries),
                "total_plaintext_bytes": total_bytes,
                "raw_objects": sum(1 for entry in entries if entry["role"] == "raw"),
                "evidence_objects": sum(1 for entry in entries if entry["role"] == "evidence"),
                "schema": SCHEMA,
            }
        except Exception:
            if published_sidecar:
                Path(str(output) + ".sha256").unlink(missing_ok=True)
            if published_archive:
                output.unlink(missing_ok=True)
            raise
        finally:
            stderr_file.close()
            temp_path.unlink(missing_ok=True)
            temp_path.with_suffix(temp_path.suffix + ".sha256").unlink(missing_ok=True)

    def _check_existing_destination(self, entry: dict[str, Any]) -> bool:
        try:
            head = self.client.head_object(Bucket=entry["bucket"], Key=entry["key"])
        except Exception as exc:
            code = str(getattr(exc, "response", {}).get("Error", {}).get("Code", ""))
            if code in {"404", "NoSuchKey", "NotFound", "NoSuchObject"}:
                return False
            raise
        if int(head.get("ContentLength", -1)) != entry["size_bytes"]:
            raise ObjectArchiveError("destination contains a conflicting object with the same content-addressed key")
        metadata = {str(name).lower(): str(value) for name, value in head.get("Metadata", {}).items()}
        if metadata.get("tenant") != "LIVE" or metadata.get("sha256") != entry["sha256"]:
            raise ObjectArchiveError("destination object metadata conflicts with the LIVE archive")
        response = self.client.get_object(Bucket=entry["bucket"], Key=entry["key"])
        body = response.get("Body")
        if body is None or not hasattr(body, "read"):
            raise ObjectArchiveError("destination S3 object has no readable body")
        digest = hashlib.sha256()
        total = 0
        try:
            while True:
                chunk = body.read(_CHUNK)
                if not chunk:
                    break
                total += len(chunk)
                if total > entry["size_bytes"]:
                    raise ObjectArchiveError("destination object exceeds its content-addressed size")
                digest.update(chunk)
        finally:
            close = getattr(body, "close", None)
            if callable(close):
                close()
        if total != entry["size_bytes"] or digest.hexdigest() != entry["sha256"]:
            raise ObjectArchiveError("destination object bytes conflict with the LIVE archive")
        return True

    def _validate_manifest(self, manifest: bytes) -> list[dict[str, Any]]:
        try:
            value = json.loads(manifest)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ObjectArchiveError("LIVE object archive manifest is not valid UTF-8 JSON") from exc
        if not isinstance(value, dict) or value.get("schema") != SCHEMA or value.get("mode") != "LIVE":
            raise ObjectArchiveError("LIVE object archive manifest schema or mode is invalid")
        if value.get("raw_bucket") != self.raw_bucket or value.get("evidence_bucket") != self.evidence_bucket:
            raise ObjectArchiveError("LIVE object archive bucket names do not match the configured destination")
        entries = value.get("entries")
        if not isinstance(entries, list) or len(entries) > self.max_objects:
            raise ObjectArchiveError("LIVE object archive entry count is invalid or exceeds its bound")
        if value.get("object_count") != len(entries):
            raise ObjectArchiveError("LIVE object archive object_count does not match its manifest")
        total_bytes = 0
        seen_keys: set[tuple[str, str]] = set()
        seen_members: set[str] = set()
        clean: list[dict[str, Any]] = []
        for index, raw in enumerate(entries):
            if not isinstance(raw, dict):
                raise ObjectArchiveError("LIVE object archive entry is not an object")
            role = raw.get("role")
            bucket = raw.get("bucket")
            key = raw.get("key")
            size = raw.get("size_bytes")
            digest = raw.get("sha256")
            content_type = raw.get("content_type")
            member = raw.get("archive_member")
            if role == "raw" and bucket == self.raw_bucket:
                expected_prefix = _RAW_PREFIX
            elif role == "evidence" and bucket == self.evidence_bucket:
                expected_prefix = _EVIDENCE_PREFIX
            else:
                raise ObjectArchiveError("LIVE object archive entry crosses the configured tenant or bucket role")
            parsed = self._role_for_key(bucket, key, self.raw_bucket, self.evidence_bucket) if isinstance(key, str) else None
            if parsed is None or parsed[0] != role or not key.startswith(expected_prefix) or parsed[1] != digest:
                raise ObjectArchiveError("LIVE object archive entry key is not canonical for its role and digest")
            if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= self.max_object_bytes:
                raise ObjectArchiveError("LIVE object archive entry size is outside its bound")
            if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                raise ObjectArchiveError("LIVE object archive entry SHA-256 is invalid")
            if not isinstance(content_type, str) or not content_type or len(content_type) > 256 or any(ch in content_type for ch in "\r\n"):
                raise ObjectArchiveError("LIVE object archive ContentType is invalid")
            expected_member = f"objects/{index:08d}.bin"
            if member != expected_member or member in seen_members:
                raise ObjectArchiveError("LIVE object archive member name is not canonical")
            identity = (bucket, key)
            if identity in seen_keys:
                raise ObjectArchiveError("LIVE object archive contains a duplicate object key")
            seen_keys.add(identity)
            seen_members.add(member)
            total_bytes += size
            if total_bytes > self.max_total_bytes:
                raise ObjectArchiveError("LIVE object archive exceeds its total-byte bound")
            clean.append(
                {
                    "role": role,
                    "bucket": bucket,
                    "key": key,
                    "size_bytes": size,
                    "sha256": digest,
                    "content_type": content_type,
                    "archive_member": member,
                }
            )
        if value.get("total_bytes") != total_bytes:
            raise ObjectArchiveError("LIVE object archive total_bytes does not match its entries")
        return clean

    def _decrypt_pass(self, archive_file: BinaryIO, identity_file: str | Path, *, apply: bool) -> dict[str, int]:
        age = shutil.which(self.age_binary) or (self.age_binary if Path(self.age_binary).is_file() else None)
        if not age:
            raise RuntimeError("age CLI is required to restore encrypted LIVE object archives")
        identity = Path(identity_file).expanduser()
        if identity.is_symlink() or not identity.is_file():
            raise ValueError("age identity must be a regular non-symlink file")
        if identity.stat().st_mode & 0o077:
            raise ValueError("age private identity file must not be accessible by group or other users")
        archive_file.seek(0)
        stderr_file = tempfile.TemporaryFile()
        process = subprocess.Popen(
            [str(age), "--decrypt", "--identity", str(identity)],
            stdin=archive_file,
            stdout=subprocess.PIPE,
            stderr=stderr_file,
        )
        assert process.stdout is not None
        restored = 0
        already_present = 0
        total_bytes = 0
        try:
            with tarfile.open(fileobj=process.stdout, mode="r|gz") as archive:
                iterator = iter(archive)
                try:
                    first = next(iterator)
                except StopIteration as exc:
                    raise ObjectArchiveError("LIVE object archive is empty") from exc
                if first.name != "manifest.json" or not first.isfile() or first.size > _MANIFEST_MAX:
                    raise ObjectArchiveError("LIVE object archive must begin with a bounded manifest.json")
                manifest_stream = archive.extractfile(first)
                if manifest_stream is None:
                    raise ObjectArchiveError("LIVE object archive manifest could not be read")
                try:
                    manifest = manifest_stream.read(_MANIFEST_MAX + 1)
                finally:
                    manifest_stream.close()
                if len(manifest) > _MANIFEST_MAX:
                    raise ObjectArchiveError("LIVE object archive manifest exceeds its bound")
                entries = self._validate_manifest(manifest)

                if not apply:
                    for entry in entries:
                        if self._check_existing_destination(entry):
                            already_present += 1

                for entry in entries:
                    try:
                        member = next(iterator)
                    except StopIteration as exc:
                        raise ObjectArchiveError("LIVE object archive is missing an object member") from exc
                    if (
                        member.name != entry["archive_member"]
                        or not member.isfile()
                        or member.issym()
                        or member.islnk()
                        or member.size != entry["size_bytes"]
                    ):
                        raise ObjectArchiveError("LIVE object archive member type, name, or size is invalid")
                    source = archive.extractfile(member)
                    if source is None:
                        raise ObjectArchiveError("LIVE object archive member could not be read")
                    spool = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") if apply else None
                    digest = hashlib.sha256()
                    size = 0
                    try:
                        while True:
                            chunk = source.read(_CHUNK)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > entry["size_bytes"]:
                                raise ObjectArchiveError("LIVE object archive member exceeds its declared size")
                            digest.update(chunk)
                            if spool is not None:
                                spool.write(chunk)
                    finally:
                        source.close()
                    if size != entry["size_bytes"] or digest.hexdigest() != entry["sha256"]:
                        if spool is not None:
                            spool.close()
                        raise ObjectArchiveError("LIVE object archive member failed SHA-256/size validation")
                    total_bytes += size
                    if apply:
                        try:
                            # Destination conflicts are preflighted in pass one. Recheck
                            # in pass two to make restore idempotent under concurrent runs.
                            if self._check_existing_destination(entry):
                                already_present += 1
                            else:
                                spool.seek(0)
                                put_args: dict[str, Any] = {
                                    "Bucket": entry["bucket"],
                                    "Key": entry["key"],
                                    "Body": spool,
                                    "ContentLength": entry["size_bytes"],
                                    "ContentType": entry["content_type"],
                                    "Metadata": {"sha256": entry["sha256"], "tenant": "LIVE"},
                                }
                                sse = os.getenv("LIVE_S3_SERVER_SIDE_ENCRYPTION", "none").strip()
                                kms = os.getenv("LIVE_S3_KMS_KEY_ID", "").strip()
                                if sse in {"AES256", "aws:kms"}:
                                    put_args["ServerSideEncryption"] = sse
                                if sse == "aws:kms":
                                    if not kms:
                                        raise ObjectArchiveError("LIVE_S3_KMS_KEY_ID is required for KMS restore")
                                    put_args["SSEKMSKeyId"] = kms
                                self.client.put_object(**put_args)
                                restored += 1
                        finally:
                            spool.close()
                try:
                    trailing_member = next(iterator)
                except StopIteration:
                    trailing_member = None
                if trailing_member is not None:
                    raise ObjectArchiveError("LIVE object archive contains unexpected trailing members")

            # Drain the decrypted stream before checking age's exit code so
            # authentication/tag failures at EOF cannot be mistaken for success.
            process.stdout.read()
            return_code = process.wait(timeout=600)
            if return_code != 0:
                stderr_file.seek(0)
                detail = stderr_file.read(2048).decode("utf-8", errors="replace")
                raise ObjectArchiveError(f"age decryption/authentication failed: {detail[-1000:]}")
            return {
                "object_count": len(entries),
                "total_bytes": total_bytes,
                "restored_objects": restored,
                "already_present_objects": already_present,
            }
        except Exception as exc:
            process_code = process.poll()
            if process_code is None:
                # A wrong age identity normally exits promptly after emitting
                # an authentication error. Give it a short chance to finish,
                # but never block forever on a consumer that stopped reading.
                try:
                    process_code = process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=15)
                    raise
            if process_code != 0:
                stderr_file.seek(0)
                detail = stderr_file.read(2048).decode("utf-8", errors="replace")
                raise ObjectArchiveError(
                    f"age decryption/authentication failed: {detail[-1000:]}"
                ) from exc
            raise
        finally:
            process.stdout.close()
            stderr_file.close()

    def restore(self, *, backup_path: str | Path, identity_file: str | Path) -> dict[str, Any]:
        backup = Path(backup_path).expanduser()
        sidecar = Path(str(backup) + ".sha256")
        if backup.is_symlink() or sidecar.is_symlink() or not backup.is_file() or not sidecar.is_file():
            raise ValueError("encrypted LIVE object archive and checksum must be regular non-symlink files")
        encrypted_size = backup.stat().st_size
        if encrypted_size < 1 or encrypted_size > self.max_archive_bytes:
            raise ObjectArchiveError("encrypted LIVE object archive is outside its configured size bound")
        line = sidecar.read_text(encoding="ascii").strip()
        parts = line.split()
        if len(parts) != 2 or parts[1] != backup.name or not _SHA256.fullmatch(parts[0]):
            raise ObjectArchiveError("LIVE object archive checksum sidecar is malformed")
        actual_digest = _sha256_file(backup)
        if actual_digest != parts[0]:
            raise ObjectArchiveError("LIVE object archive failed its SHA-256 sidecar check")

        with backup.open("rb") as archive_file:
            # Pass one fully decrypts, parses, and verifies every member and
            # preflights all existing destinations before any S3 write occurs.
            preflight = self._decrypt_pass(archive_file, identity_file, apply=False)
            archive_file.seek(0)
            # Pass two repeats authentication and applies only missing objects.
            applied = self._decrypt_pass(archive_file, identity_file, apply=True)
        return {
            "passed": True,
            "mode": "LIVE",
            "archive": str(backup),
            "sha256": actual_digest,
            "encrypted_bytes": encrypted_size,
            "object_count": applied["object_count"],
            "total_plaintext_bytes": applied["total_bytes"],
            "restored_objects": applied["restored_objects"],
            "already_present_objects": applied["already_present_objects"],
            "preflight_existing_objects": preflight["already_present_objects"],
            "schema": SCHEMA,
            "restore_semantics": "additive; no destination object is deleted or overwritten",
        }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _integer_setting(name: str, default: int, *, lower: int, upper: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if not lower <= value <= upper:
        raise RuntimeError(f"{name} must be between {lower} and {upper}")
    return value


def _build_archive_from_env() -> LiveObjectArchive:
    mode = os.getenv("SOC_MODE", os.getenv("CHAIN2WIRE_MODE", "")).strip().upper()
    if mode != "LIVE":
        raise RuntimeError("LIVE object archive refuses to run unless SOC_MODE=LIVE")
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("install the LIVE extra (boto3) for S3 object archive support") from exc

    endpoint = os.getenv("LIVE_S3_ENDPOINT_URL", "").strip()
    region = os.getenv("LIVE_S3_REGION", "us-east-1").strip()
    access_key = os.getenv("LIVE_S3_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("LIVE_S3_SECRET_ACCESS_KEY", "").strip()
    if not endpoint or not region or not access_key or len(secret_key) < 24:
        raise RuntimeError("LIVE S3 endpoint, region and dedicated credentials are required")
    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=region,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4", retries={"max_attempts": 5, "mode": "standard"}),
    )
    return LiveObjectArchive(
        client,
        raw_bucket=os.getenv("LIVE_RAW_BUCKET", "").strip(),
        evidence_bucket=os.getenv("LIVE_EVIDENCE_BUCKET", "").strip(),
        age_binary=os.getenv("AGE_BINARY", "age").strip(),
        max_objects=_integer_setting("LIVE_OBJECT_BACKUP_MAX_OBJECTS", 50_000, lower=1, upper=100_000),
        max_object_bytes=_integer_setting("LIVE_OBJECT_BACKUP_MAX_OBJECT_BYTES", 512 * 1024 * 1024, lower=1, upper=2 * 1024 * 1024 * 1024),
        max_total_bytes=_integer_setting("LIVE_OBJECT_BACKUP_MAX_TOTAL_BYTES", 20 * 1024 * 1024 * 1024, lower=1, upper=100 * 1024 * 1024 * 1024),
        max_archive_bytes=_integer_setting("LIVE_OBJECT_BACKUP_MAX_ARCHIVE_BYTES", 22 * 1024 * 1024 * 1024, lower=1, upper=110 * 1024 * 1024 * 1024),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Encrypted LIVE content-addressed S3 object snapshot")
    subparsers = parser.add_subparsers(dest="operation", required=True)
    backup_parser = subparsers.add_parser("backup", help="Create an age-encrypted snapshot of currently visible LIVE objects")
    backup_parser.add_argument("--recipient", required=True, help="age1 public recipient")
    backup_parser.add_argument("--output", required=True, help="new encrypted archive path")
    restore_parser = subparsers.add_parser("restore", help="Preflight and additively restore a verified archive")
    restore_parser.add_argument("--backup", required=True, help="encrypted archive path")
    restore_parser.add_argument("--identity", required=True, help="protected age private identity file")
    args = parser.parse_args()
    archive = _build_archive_from_env()
    if args.operation == "backup":
        report = archive.backup(recipient=args.recipient, output_path=args.output)
    else:
        report = archive.restore(backup_path=args.backup, identity_file=args.identity)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
