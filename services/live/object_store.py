"""S3-compatible, content-addressed storage for LIVE raw telemetry and evidence."""
from __future__ import annotations

import hashlib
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

    def check(self) -> bool:
        self.client.head_bucket(Bucket=self.raw_bucket)
        self.client.head_bucket(Bucket=self.evidence_bucket)
        return True

    def put_raw(self, body: bytes, *, content_type: str = "application/octet-stream") -> StoredObject:
        return self._put(self.raw_bucket, "LIVE/raw/sha256/", body, content_type)

    def put_evidence(self, body: bytes, *, content_type: str = "application/json") -> StoredObject:
        return self._put(self.evidence_bucket, "LIVE/evidence/sha256/", body, content_type)

    def _put(self, bucket: str, prefix: str, body: bytes, content_type: str) -> StoredObject:
        if not isinstance(body, bytes) or not body:
            raise ValueError("forensic object must be non-empty bytes")
        digest = hashlib.sha256(body).hexdigest()
        key = f"{prefix}{digest[:2]}/{digest}"
        try:
            existing = self.client.head_object(Bucket=bucket, Key=key)
            metadata = {str(k).lower(): str(v) for k, v in existing.get("Metadata", {}).items()}
            if metadata.get("sha256") != digest or int(existing.get("ContentLength", -1)) != len(body):
                raise RuntimeError("content-addressed object metadata does not match its SHA-256 key")
            return StoredObject(bucket, key, digest, len(body))
        except Exception as exc:
            response = getattr(exc, "response", {})
            code = str(response.get("Error", {}).get("Code", ""))
            if code not in {"404", "NoSuchKey", "NotFound", "NoSuchObject"}:
                # A missing object is the only reason to proceed to PUT. Access,
                # connectivity, and service errors must fail the request closed.
                raise
        self.client.put_object(
            Bucket=bucket,
            Key=key,
            Body=body,
            ContentType=content_type,
            Metadata={"sha256": digest, "tenant": "LIVE"},
        )
        stored = self.client.head_object(Bucket=bucket, Key=key)
        metadata = {str(k).lower(): str(v) for k, v in stored.get("Metadata", {}).items()}
        if metadata.get("sha256") != digest or int(stored.get("ContentLength", -1)) != len(body):
            raise RuntimeError("S3-compatible store failed post-upload integrity verification")
        return StoredObject(bucket, key, digest, len(body))

    def verify(self, bucket: str, key: str, sha256: str) -> bool:
        expected_prefix = "LIVE/raw/sha256/" if bucket == self.raw_bucket else "LIVE/evidence/sha256/"
        if bucket not in {self.raw_bucket, self.evidence_bucket} or not key.startswith(expected_prefix):
            raise ValueError("LIVE object reference is outside the configured tenant bucket/prefix")
        head = self.client.head_object(Bucket=bucket, Key=key)
        metadata = {str(k).lower(): str(v) for k, v in head.get("Metadata", {}).items()}
        if metadata.get("tenant") != "LIVE" or metadata.get("sha256") != sha256:
            raise RuntimeError("forensic object failed tenant or SHA-256 integrity verification")
        if not key.endswith("/" + sha256):
            raise RuntimeError("forensic object key does not match its SHA-256 digest")
        return True
