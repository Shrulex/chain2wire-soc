"""Application-role S3 backup and restore worker for an ephemeral LIVE drill."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from typing import Any

from services.live.object_store import S3ObjectStore
from services.live.settings import LiveSettings

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def raw_key_for_sha(sha256: str) -> str:
    if not _SHA256.fullmatch(sha256):
        raise ValueError("SHA-256 must be 64 lowercase hexadecimal characters")
    return f"LIVE/raw/sha256/{sha256[:2]}/{sha256}"


def evidence_key_for_sha(sha256: str) -> str:
    if not _SHA256.fullmatch(sha256):
        raise ValueError("SHA-256 must be 64 lowercase hexadecimal characters")
    return f"LIVE/evidence/sha256/{sha256[:2]}/{sha256}"


def _read_verified(
    store: S3ObjectStore,
    *,
    bucket: str,
    key: str,
    sha256: str,
    size_bytes: int,
    max_bytes: int,
) -> tuple[bytes, str]:
    store.verify(
        bucket,
        key,
        sha256,
        expected_size=size_bytes,
        max_bytes=max_bytes,
    )
    head = store.client.head_object(Bucket=bucket, Key=key)
    response = store.client.get_object(Bucket=bucket, Key=key)
    body = response.get("Body")
    if body is None or not hasattr(body, "read"):
        raise RuntimeError("S3 returned no readable body during backup/restore")
    try:
        content = body.read(max_bytes + 1)
    finally:
        close = getattr(body, "close", None)
        if callable(close):
            close()
    if not isinstance(content, bytes) or len(content) != size_bytes:
        raise RuntimeError("S3 object has an unexpected size during backup/restore")
    if hashlib.sha256(content).hexdigest() != sha256:
        raise RuntimeError("S3 object bytes do not match the expected SHA-256 digest")
    return content, str(head.get("ContentType") or "application/octet-stream")


def backup(raw_key: str, sha256: str, size_bytes: int) -> dict[str, Any]:
    settings = LiveSettings.from_env()
    store = S3ObjectStore(settings)
    if settings.mode != "LIVE":
        raise RuntimeError("S3 recovery worker refuses to run outside LIVE")
    if raw_key != raw_key_for_sha(sha256):
        raise ValueError("source key is outside the canonical LIVE raw-object path")
    if isinstance(size_bytes, bool) or not 1 <= size_bytes <= settings.max_event_bytes:
        raise ValueError("source size is outside the LIVE configured bound")

    content, content_type = _read_verified(
        store,
        bucket=store.raw_bucket,
        key=raw_key,
        sha256=sha256,
        size_bytes=size_bytes,
        max_bytes=settings.max_event_bytes,
    )
    saved = store.put_evidence(content, content_type=content_type)
    if saved.key != evidence_key_for_sha(sha256) or saved.sha256 != sha256:
        raise RuntimeError("backup was not written to its canonical LIVE evidence key")
    store.verify(
        saved.bucket,
        saved.key,
        sha256,
        expected_size=size_bytes,
        max_bytes=settings.max_event_bytes,
    )
    return {
        "passed": True,
        "operation": "backup",
        "source_bucket": store.raw_bucket,
        "source_key": raw_key,
        "backup_bucket": store.evidence_bucket,
        "backup_key": saved.key,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "source_bytes_verified": True,
        "backup_bytes_verified": True,
    }


def restore(
    raw_key: str,
    backup_key: str,
    sha256: str,
    size_bytes: int,
) -> dict[str, Any]:
    settings = LiveSettings.from_env()
    store = S3ObjectStore(settings)
    if settings.mode != "LIVE":
        raise RuntimeError("S3 recovery worker refuses to run outside LIVE")
    if raw_key != raw_key_for_sha(sha256):
        raise ValueError("destination is outside the canonical LIVE raw-object path")
    if backup_key != evidence_key_for_sha(sha256):
        raise ValueError("source is outside the canonical LIVE evidence path")
    if isinstance(size_bytes, bool) or not 1 <= size_bytes <= settings.max_event_bytes:
        raise ValueError("restore size is outside the LIVE configured bound")

    content, content_type = _read_verified(
        store,
        bucket=store.evidence_bucket,
        key=backup_key,
        sha256=sha256,
        size_bytes=size_bytes,
        max_bytes=settings.max_event_bytes,
    )
    restored = store.put_raw(content, content_type=content_type)
    if (
        restored.key != raw_key
        or restored.sha256 != sha256
        or restored.size_bytes != size_bytes
    ):
        raise RuntimeError("restored raw object does not match the original content address")
    store.verify(
        restored.bucket,
        restored.key,
        sha256,
        expected_size=size_bytes,
        max_bytes=settings.max_event_bytes,
    )
    return {
        "passed": True,
        "operation": "restore",
        "backup_bucket": store.evidence_bucket,
        "backup_key": backup_key,
        "restored_bucket": restored.bucket,
        "restored_key": restored.key,
        "sha256": sha256,
        "size_bytes": size_bytes,
        "restored_bytes_verified": True,
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "usage: python -m eval.s3_object_restore_worker backup <raw-key> <sha256> <size> "
            "| restore <raw-key> <evidence-key> <sha256> <size>"
        )
    operation = sys.argv[1]
    if operation == "backup" and len(sys.argv) == 5:
        result = backup(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    elif operation == "restore" and len(sys.argv) == 6:
        result = restore(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
    else:
        raise SystemExit("invalid S3 restore worker arguments")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
