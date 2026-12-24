"""Publish age-encrypted LIVE backup artifacts to a separate versioned S3 store.

The publisher never receives plaintext database/object data: callers pass only
already-encrypted files and their SHA-256 sidecars. Destination storage is
operator-provisioned and must be independently administered from LIVE storage.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
_CHUNK_BYTES = 1024 * 1024
_MAX_ARTIFACT_BYTES = 110 * 1024 * 1024 * 1024


class OffsiteBackupError(RuntimeError):
    """An off-site backup failed validation, upload, or remote verification."""


def _file_sha256(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        while chunk := stream.read(_CHUNK_BYTES):
            total += len(chunk)
            if total > _MAX_ARTIFACT_BYTES:
                raise OffsiteBackupError("backup artifact exceeds the configured 110 GiB safety bound")
            digest.update(chunk)
    return digest.hexdigest(), total


def _require_regular_file(path_value: str | Path, label: str) -> Path:
    path = Path(path_value).expanduser()
    if path.is_symlink() or not path.is_file():
        raise OffsiteBackupError(f"{label} must be a regular non-symlink file")
    return path.resolve(strict=True)


def _is_not_found(exc: Exception) -> bool:
    response = getattr(exc, "response", None)
    if not isinstance(response, dict):
        return False
    error = response.get("Error", {})
    metadata = response.get("ResponseMetadata", {})
    code = str(error.get("Code", ""))
    status = metadata.get("HTTPStatusCode")
    return code in {"404", "NoSuchKey", "NotFound"} or status == 404


class OffsiteS3BackupPublisher:
    """Content-addressed encrypted-artifact publisher with remote read-back."""

    def __init__(
        self,
        client: Any,
        *,
        bucket: str,
        prefix: str,
        live_storage_id: str,
        offsite_storage_id: str,
        live_buckets: tuple[str, ...],
        server_side_encryption: str = "AES256",
        kms_key_id: str = "",
    ) -> None:
        if not _BUCKET.fullmatch(bucket):
            raise ValueError("off-site S3 bucket name is invalid")
        if not isinstance(prefix, str) or not prefix.strip() or prefix.startswith("/") or ".." in prefix.split("/"):
            raise ValueError("off-site S3 prefix must be a non-empty relative object prefix")
        identity_pattern = re.compile(r"^[A-Za-z0-9._:@/-]{1,128}$")
        if (
            not isinstance(live_storage_id, str)
            or not identity_pattern.fullmatch(live_storage_id.strip())
            or not isinstance(offsite_storage_id, str)
            or not identity_pattern.fullmatch(offsite_storage_id.strip())
            or live_storage_id.strip() == offsite_storage_id.strip()
        ):
            raise ValueError("LIVE and off-site storage administration identifiers must be distinct valid identifiers")
        if bucket in set(live_buckets):
            raise ValueError("off-site bucket must not be either configured LIVE raw/evidence bucket")
        if server_side_encryption not in {"AES256", "aws:kms"}:
            raise ValueError("off-site artifacts require AES256 or aws:kms server-side encryption")
        if server_side_encryption == "aws:kms" and not kms_key_id.strip():
            raise ValueError("OFFSITE_S3_KMS_KEY_ID is required when using aws:kms")
        if server_side_encryption == "AES256" and kms_key_id.strip():
            raise ValueError("OFFSITE_S3_KMS_KEY_ID must be empty when using AES256")
        self.client = client
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.live_storage_id = live_storage_id.strip()
        self.offsite_storage_id = offsite_storage_id.strip()
        self.server_side_encryption = server_side_encryption
        self.kms_key_id = kms_key_id.strip()

    def _require_versioning(self) -> None:
        try:
            state = self.client.get_bucket_versioning(Bucket=self.bucket)
        except Exception as exc:
            raise OffsiteBackupError("could not verify off-site bucket versioning") from exc
        if state.get("Status") != "Enabled":
            raise OffsiteBackupError("off-site bucket versioning must be enabled before publishing backups")

    def _head(self, key: str) -> dict[str, Any] | None:
        try:
            return self.client.head_object(Bucket=self.bucket, Key=key)
        except Exception as exc:
            if _is_not_found(exc):
                return None
            raise OffsiteBackupError("could not inspect the off-site backup object") from exc

    def _remote_digest(self, key: str, *, version_id: str | None = None) -> tuple[str, int]:
        request: dict[str, Any] = {"Bucket": self.bucket, "Key": key}
        if version_id:
            request["VersionId"] = version_id
        try:
            response = self.client.get_object(**request)
            body = response["Body"]
            digest = hashlib.sha256()
            size = 0
            try:
                while chunk := body.read(_CHUNK_BYTES):
                    size += len(chunk)
                    if size > _MAX_ARTIFACT_BYTES:
                        raise OffsiteBackupError("remote backup object exceeds the configured safety bound")
                    digest.update(chunk)
            finally:
                body.close()
            return digest.hexdigest(), size
        except OffsiteBackupError:
            raise
        except Exception as exc:
            raise OffsiteBackupError("could not read back the off-site backup object") from exc

    def _upload_one(self, path: Path, key: str, digest: str, size: int, *, media_type: str) -> dict[str, Any]:
        current = self._head(key)
        if current is None:
            extra: dict[str, Any] = {
                "Metadata": {
                    "sha256": digest,
                    "source-storage-id": self.live_storage_id,
                    "destination-storage-id": self.offsite_storage_id,
                    "backup-kind": "age-encrypted",
                },
                "ContentType": media_type,
                "ServerSideEncryption": self.server_side_encryption,
            }
            if self.server_side_encryption == "aws:kms":
                extra["SSEKMSKeyId"] = self.kms_key_id
            try:
                self.client.upload_file(str(path), self.bucket, key, ExtraArgs=extra)
            except Exception as exc:
                raise OffsiteBackupError("off-site S3 upload failed") from exc
            current = self._head(key)
            if current is None:
                raise OffsiteBackupError("off-site S3 object is not visible after upload")
        metadata = {str(k).lower(): str(v) for k, v in current.get("Metadata", {}).items()}
        if (
            int(current.get("ContentLength", -1)) != size
            or metadata.get("sha256") != digest
            or metadata.get("source-storage-id") != self.live_storage_id
            or metadata.get("destination-storage-id") != self.offsite_storage_id
            or metadata.get("backup-kind") != "age-encrypted"
            or current.get("ServerSideEncryption") != self.server_side_encryption
            or (
                self.server_side_encryption == "aws:kms"
                and current.get("SSEKMSKeyId") != self.kms_key_id
            )
        ):
            raise OffsiteBackupError("off-site S3 object metadata does not match the encrypted artifact")
        version_id = current.get("VersionId")
        if not isinstance(version_id, str) or not version_id or version_id == "null":
            raise OffsiteBackupError("off-site S3 object is not protected by bucket versioning")
        actual_digest, actual_size = self._remote_digest(
            key, version_id=str(version_id) if version_id else None
        )
        if actual_size != size or actual_digest != digest:
            raise OffsiteBackupError("off-site S3 read-back SHA-256 verification failed")
        return {
            "key": key,
            "sha256": digest,
            "size_bytes": size,
            "version_id": version_id,
            "server_side_encryption": current.get("ServerSideEncryption"),
            "verified": True,
        }

    def publish(self, archive_path: str | Path) -> dict[str, Any]:
        archive = _require_regular_file(archive_path, "encrypted backup archive")
        sidecar = _require_regular_file(str(archive) + ".sha256", "backup checksum sidecar")
        with archive.open("rb") as stream:
            age_header = stream.readline(64)
        if age_header != b"age-encryption.org/v1\n":
            raise OffsiteBackupError("backup input is not an age-encrypted archive")
        archive_digest, archive_size = _file_sha256(archive)
        if archive_size < 1:
            raise OffsiteBackupError("encrypted backup archive must not be empty")
        try:
            sidecar_parts = sidecar.read_text(encoding="ascii").strip().split()
        except (OSError, UnicodeDecodeError) as exc:
            raise OffsiteBackupError("backup checksum sidecar could not be read") from exc
        if (
            len(sidecar_parts) != 2
            or sidecar_parts[0] != archive_digest
            or sidecar_parts[1] != archive.name
            or not _SHA256.fullmatch(sidecar_parts[0])
        ):
            raise OffsiteBackupError("backup checksum sidecar does not match the encrypted archive")
        self._require_versioning()
        # The digest in the key makes repeated publication idempotent. Different
        # archive content necessarily receives a different object key.
        base_key = f"{self.prefix}/sha256/{archive_digest[:2]}/{archive_digest}/{archive.name}"
        archive_record = self._upload_one(
            archive, base_key, archive_digest, archive_size,
            media_type="application/octet-stream",
        )
        sidecar_digest, sidecar_size = _file_sha256(sidecar)
        sidecar_record = self._upload_one(
            sidecar, base_key + ".sha256", sidecar_digest, sidecar_size,
            media_type="text/plain",
        )
        return {
            "passed": True,
            "backup_kind": "age-encrypted",
            "archive": archive_record,
            "checksum_sidecar": sidecar_record,
            "bucket": self.bucket,
            "prefix": self.prefix,
            "live_storage_id": self.live_storage_id,
            "offsite_storage_id": self.offsite_storage_id,
            "verification": "remote GET read-back SHA-256 and byte-count match",
        }


def _build_publisher_from_env(bucket: str, prefix: str) -> OffsiteS3BackupPublisher:
    mode = os.getenv("SOC_MODE", os.getenv("CHAIN2WIRE_MODE", "")).strip().upper()
    if mode != "LIVE":
        raise RuntimeError("off-site LIVE backup publishing requires SOC_MODE=LIVE")
    endpoint = os.getenv("OFFSITE_S3_ENDPOINT_URL", "").strip()
    if endpoint:
        parsed = urlsplit(endpoint)
        hostname = (parsed.hostname or "").strip().lower()
        loopback = hostname == "localhost"
        if not loopback and hostname:
            try:
                loopback = ipaddress.ip_address(hostname).is_loopback
            except ValueError:
                loopback = False
        secure_scheme = parsed.scheme == "https"
        local_test_scheme = parsed.scheme == "http" and loopback
        if (
            not (secure_scheme or local_test_scheme)
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise RuntimeError(
                "OFFSITE_S3_ENDPOINT_URL must be HTTPS; HTTP is permitted only for a loopback local test endpoint, "
                "without credentials or query parameters"
            )
    region = os.getenv("OFFSITE_S3_REGION", "").strip()
    if not region:
        raise RuntimeError("OFFSITE_S3_REGION is required")
    access_key = os.getenv("OFFSITE_S3_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("OFFSITE_S3_SECRET_ACCESS_KEY", "").strip()
    use_default = os.getenv("OFFSITE_S3_USE_DEFAULT_CREDENTIALS", "").strip().lower() == "true"
    if use_default:
        if access_key or secret_key:
            raise RuntimeError("do not combine OFFSITE_S3_USE_DEFAULT_CREDENTIALS with explicit access keys")
    elif not access_key or len(secret_key.encode("utf-8")) < 24:
        raise RuntimeError("off-site S3 credentials are required, or explicitly enable the default credential chain")
    encryption = os.getenv("OFFSITE_S3_SERVER_SIDE_ENCRYPTION", "AES256").strip()
    kms_key = os.getenv("OFFSITE_S3_KMS_KEY_ID", "").strip()
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("install the LIVE extra (boto3) for off-site backup support") from exc
    client_args: dict[str, Any] = {
        "region_name": region,
        "config": Config(
            signature_version="s3v4",
            retries={"max_attempts": 5, "mode": "standard"},
            connect_timeout=5,
            read_timeout=60,
        ),
    }
    if endpoint:
        client_args["endpoint_url"] = endpoint
    if not use_default:
        client_args["aws_access_key_id"] = access_key
        client_args["aws_secret_access_key"] = secret_key
    client = boto3.client("s3", **client_args)
    live_raw = os.getenv("LIVE_RAW_BUCKET", "").strip()
    live_evidence = os.getenv("LIVE_EVIDENCE_BUCKET", "").strip()
    return OffsiteS3BackupPublisher(
        client,
        bucket=bucket,
        prefix=prefix,
        live_storage_id=os.getenv("LIVE_STORAGE_ADMIN_ID", "").strip(),
        offsite_storage_id=os.getenv("OFFSITE_STORAGE_ADMIN_ID", "").strip(),
        live_buckets=tuple(x for x in (live_raw, live_evidence) if x),
        server_side_encryption=encryption,
        kms_key_id=kms_key,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publish already-age-encrypted LIVE backup artifacts to independent versioned S3 storage"
    )
    parser.add_argument("--archive", required=True, help="age-encrypted backup file (.dump.age or object .age)")
    parser.add_argument("--bucket", required=True, help="operator-provisioned off-site versioned S3 bucket")
    parser.add_argument("--prefix", default="chain2wire/live-backups", help="off-site object prefix")
    args = parser.parse_args()
    publisher = _build_publisher_from_env(args.bucket, args.prefix)
    print(json.dumps(publisher.publish(args.archive), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
