"""S3-compatible, content-addressed storage for LIVE raw telemetry and evidence."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class StoredObject:
    bucket: str
    key: str
    sha256: str
    size_bytes: int


class S3ObjectStore:
    def __init__(self, settings: Any, client: Any | None = None) -> None:
        if client is None:
            try:
                import boto3
                from botocore.config import Config
            except ImportError as exc:
                raise RuntimeError("install the live extra to use S3-compatible evidence storage") from exc
            client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                region_name=settings.s3_region,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                config=Config(signature_version="s3v4", retries={"max_attempts": 5, "mode": "standard"}),
            )
        self.client = client
        self.raw_bucket = settings.raw_bucket
        self.evidence_bucket = settings.evidence_bucket
        self.tenant_id = str(getattr(settings, "tenant_id", getattr(settings, "mode", "LIVE"))).upper()
        self.sse_mode = str(getattr(settings, "s3_server_side_encryption", "none") or "none")
        self.sse_kms_key_id = str(getattr(settings, "s3_kms_key_id", "") or "")

    def close(self) -> None:
        """Close the underlying S3 HTTP client when it exposes a close method."""
        close = getattr(self.client, "close", None)
        if callable(close):
            close()

    def check(self) -> bool:
        self.client.head_bucket(Bucket=self.raw_bucket)
        self.client.head_bucket(Bucket=self.evidence_bucket)
        return True

    @staticmethod
    def _is_not_found(exc: Exception) -> bool:
        response = getattr(exc, "response", {})
        code = str(response.get("Error", {}).get("Code", "")) if isinstance(response, dict) else ""
        return code in {"404", "NoSuchKey", "NotFound", "NoSuchObject"}

    def put_raw(self, body: bytes, *, content_type: str = "application/octet-stream") -> StoredObject:
        return self._put(self.raw_bucket, f"{self.tenant_id}/raw/sha256/", body, content_type)

    def put_evidence(self, body: bytes, *, content_type: str = "application/json") -> StoredObject:
        return self._put(self.evidence_bucket, f"{self.tenant_id}/evidence/sha256/", body, content_type)

    def _put(self, bucket: str, prefix: str, body: bytes, content_type: str) -> StoredObject:
        if not isinstance(body, bytes) or not body:
            raise ValueError("forensic object must be non-empty bytes")
        digest = hashlib.sha256(body).hexdigest()
        key = f"{prefix}{digest[:2]}/{digest}"
        try:
            existing = self.client.head_object(Bucket=bucket, Key=key)
        except Exception as exc:
            if not self._is_not_found(exc):
                raise
        else:
            if int(existing.get("ContentLength", -1)) != len(body):
                raise RuntimeError("content-addressed object length does not match its SHA-256 key")
            self.verify(bucket, key, digest, expected_size=len(body), max_bytes=len(body))
            return StoredObject(bucket, key, digest, len(body))

        put_args = {
            "Bucket": bucket,
            "Key": key,
            "Body": body,
            "ContentType": content_type,
            "Metadata": {"sha256": digest, "tenant": self.tenant_id},
        }
        if self.sse_mode in {"AES256", "aws:kms"}:
            put_args["ServerSideEncryption"] = self.sse_mode
        if self.sse_mode == "aws:kms":
            if not self.sse_kms_key_id:
                raise RuntimeError("S3 KMS key ID is required for aws:kms server-side encryption")
            put_args["SSEKMSKeyId"] = self.sse_kms_key_id
        self.client.put_object(**put_args)
        self.verify(bucket, key, digest, expected_size=len(body), max_bytes=len(body))
        return StoredObject(bucket, key, digest, len(body))

    def delete_tenant_objects(self, *, prefix: str | None = None) -> int:
        """Delete current and noncurrent object versions in this tenant bucket only."""
        tenant_prefix = f"{self.tenant_id}/"
        if prefix is not None:
            if not prefix.startswith(tenant_prefix):
                raise ValueError("object deletion prefix is outside the configured tenant")
            tenant_prefix = prefix
        deleted = 0
        for bucket in (self.raw_bucket, self.evidence_bucket):
            paginator = self.client.get_paginator("list_object_versions")
            for page in paginator.paginate(Bucket=bucket, Prefix=tenant_prefix):
                objects = [
                    {"Key": item["Key"], "VersionId": item["VersionId"]}
                    for item in [*page.get("Versions", []), *page.get("DeleteMarkers", [])]
                ]
                for start in range(0, len(objects), 1000):
                    batch = objects[start:start + 1000]
                    if batch:
                        self.client.delete_objects(
                            Bucket=bucket,
                            Delete={"Objects": batch, "Quiet": True},
                        )
                        deleted += len(batch)
        return deleted

    def verify(
        self,
        bucket: str,
        key: str,
        sha256: str,
        *,
        expected_size: int | None = None,
        max_bytes: int = 100 * 1024 * 1024,
    ) -> bool:
        if bucket == self.raw_bucket:
            expected_prefix = f"{self.tenant_id}/raw/sha256/"
        elif bucket == self.evidence_bucket:
            expected_prefix = f"{self.tenant_id}/evidence/sha256/"
        else:
            raise ValueError("LIVE object reference is outside the configured tenant buckets")
        if not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise ValueError("LIVE object SHA-256 must be 64 lowercase hexadecimal characters")
        if key != f"{expected_prefix}{sha256[:2]}/{sha256}":
            raise ValueError("LIVE object key does not match its tenant prefix and SHA-256 digest")
        if max_bytes < 1 or (expected_size is not None and (expected_size < 1 or expected_size > max_bytes)):
            raise ValueError("LIVE object size exceeds the configured verification bound")

        try:
            head = self.client.head_object(Bucket=bucket, Key=key)
            metadata = {str(k).lower(): str(v) for k, v in head.get("Metadata", {}).items()}
            stored_length = int(head.get("ContentLength", -1))
            if metadata.get("tenant") != self.tenant_id or metadata.get("sha256") != sha256:
                raise RuntimeError("forensic object failed tenant or SHA-256 metadata verification")
            if self.sse_mode in {"AES256", "aws:kms"}:
                if head.get("ServerSideEncryption") != self.sse_mode:
                    raise RuntimeError("forensic object did not retain the configured server-side encryption")
                if self.sse_mode == "aws:kms" and head.get("SSEKMSKeyId") != self.sse_kms_key_id:
                    raise RuntimeError("forensic object does not use the configured KMS key")
            if stored_length < 1 or stored_length > max_bytes:
                raise RuntimeError("forensic object length is outside the configured verification bound")
            if expected_size is not None and stored_length != expected_size:
                raise RuntimeError("forensic object length does not match the event envelope")
            response = self.client.get_object(Bucket=bucket, Key=key)
        except Exception as exc:
            if self._is_not_found(exc):
                raise RuntimeError("forensic object is missing from the configured LIVE bucket") from exc
            raise

        body = response.get("Body")
        if body is None or not hasattr(body, "read"):
            raise RuntimeError("forensic object store returned no readable object body")
        try:
            content = body.read(max_bytes + 1)
        finally:
            close = getattr(body, "close", None)
            if callable(close):
                close()
        if not isinstance(content, bytes) or not content or len(content) > max_bytes:
            raise RuntimeError("forensic object body is empty or exceeds the verification bound")
        if expected_size is not None and len(content) != expected_size:
            raise RuntimeError("forensic object body length does not match the event envelope")
        if len(content) != stored_length or hashlib.sha256(content).hexdigest() != sha256:
            raise RuntimeError("forensic object bytes failed SHA-256 integrity verification")
        return True
