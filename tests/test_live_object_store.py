from __future__ import annotations

import hashlib
import io

import pytest

from services.live.object_store import S3ObjectStore


class MissingObject(Exception):
    response = {"Error": {"Code": "404"}}


class FakeS3:
    def __init__(self):
        self.objects = {}

    def head_bucket(self, **_kwargs):
        return {}

    def head_object(self, *, Bucket, Key):
        try:
            stored = self.objects[(Bucket, Key)]
            body, metadata = stored[0], stored[1]
        except KeyError as exc:
            raise MissingObject() from exc
        return {
            "ContentLength": len(body),
            "Metadata": metadata,
            **(stored[2] if len(stored) > 2 else {}),
        }

    def put_object(self, *, Bucket, Key, Body, Metadata, **kwargs):
        self.objects[(Bucket, Key)] = (Body, Metadata, kwargs)
        return {}

    def get_object(self, *, Bucket, Key):
        try:
            body = self.objects[(Bucket, Key)][0]
        except KeyError as exc:
            raise MissingObject() from exc
        return {"Body": io.BytesIO(body)}


class Settings:
    raw_bucket = "chain2wire-live-raw"
    evidence_bucket = "chain2wire-live-evidence"


def test_object_store_puts_content_addressed_raw_and_evidence():
    client = FakeS3()
    store = S3ObjectStore(Settings(), client=client)
    raw = b'{"event":"raw"}'
    evidence = b'{"alert":"evidence"}'

    raw_ref = store.put_raw(raw)
    evidence_ref = store.put_evidence(evidence)

    assert raw_ref.bucket == Settings.raw_bucket
    assert raw_ref.key == f"LIVE/raw/sha256/{raw_ref.sha256[:2]}/{raw_ref.sha256}"
    assert evidence_ref.bucket == Settings.evidence_bucket
    assert store.verify(raw_ref.bucket, raw_ref.key, raw_ref.sha256, expected_size=len(raw), max_bytes=1024)
    assert store.verify(evidence_ref.bucket, evidence_ref.key, evidence_ref.sha256, expected_size=len(evidence), max_bytes=1024)


def test_existing_content_addressed_object_is_verified_before_reuse():
    client = FakeS3()
    store = S3ObjectStore(Settings(), client=client)
    payload = b"same payload"
    first = store.put_raw(payload)
    second = store.put_raw(payload)
    assert first == second
    assert len(client.objects) == 1


def test_metadata_spoof_does_not_hide_corrupted_stored_bytes():
    client = FakeS3()
    store = S3ObjectStore(Settings(), client=client)
    payload = b"forensic evidence"
    reference = store.put_evidence(payload)
    client.objects[(reference.bucket, reference.key)] = (
        b"tampered evidence",
        {"sha256": reference.sha256, "tenant": "LIVE"},
    )

    with pytest.raises(RuntimeError, match="SHA-256 integrity"):
        store.verify(reference.bucket, reference.key, reference.sha256, expected_size=len(payload), max_bytes=1024)


def test_store_rejects_cross_tenant_bucket_and_noncanonical_key():
    store = S3ObjectStore(Settings(), client=FakeS3())
    digest = hashlib.sha256(b"data").hexdigest()
    with pytest.raises(ValueError, match="tenant buckets"):
        store.verify("demo-bucket", f"LIVE/raw/sha256/{digest[:2]}/{digest}", digest)
    with pytest.raises(ValueError, match="tenant prefix"):
        store.verify(Settings.raw_bucket, f"LIVE/evidence/sha256/{digest[:2]}/{digest}", digest)


def test_verify_fails_closed_on_missing_object():
    store = S3ObjectStore(Settings(), client=FakeS3())
    digest = hashlib.sha256(b"data").hexdigest()
    key = f"LIVE/raw/sha256/{digest[:2]}/{digest}"
    with pytest.raises(RuntimeError, match="missing"):
        store.verify(Settings.raw_bucket, key, digest)



def test_object_store_requests_and_verifies_aes256_server_side_encryption():
    class EncryptedSettings(Settings):
        s3_server_side_encryption = "AES256"
        s3_kms_key_id = ""

    client = FakeS3()
    store = S3ObjectStore(EncryptedSettings(), client=client)
    payload = b"encrypted forensic bytes"
    reference = store.put_evidence(payload)

    saved = client.objects[(reference.bucket, reference.key)]
    assert saved[2]["ServerSideEncryption"] == "AES256"
    assert store.verify(
        reference.bucket, reference.key, reference.sha256,
        expected_size=len(payload), max_bytes=1024,
    )


def test_object_store_rejects_objects_without_required_server_side_encryption():
    class EncryptedSettings(Settings):
        s3_server_side_encryption = "AES256"
        s3_kms_key_id = ""

    client = FakeS3()
    store = S3ObjectStore(EncryptedSettings(), client=client)
    payload = b"forensic evidence"
    reference = store.put_evidence(payload)
    key = (reference.bucket, reference.key)
    body, metadata, _ = client.objects[key]
    client.objects[key] = (body, metadata, {"ServerSideEncryption": "aws:kms"})

    with pytest.raises(RuntimeError, match="configured server-side encryption"):
        store.verify(
            reference.bucket, reference.key, reference.sha256,
            expected_size=len(payload), max_bytes=1024,
        )


def test_kms_storage_requires_key_id_before_upload():
    class KmsSettings(Settings):
        s3_server_side_encryption = "aws:kms"
        s3_kms_key_id = ""

    store = S3ObjectStore(KmsSettings(), client=FakeS3())
    with pytest.raises(RuntimeError, match="KMS key ID"):
        store.put_raw(b"secret bytes")


def test_object_store_close_releases_owned_s3_client():
    class ClosableS3(FakeS3):
        def __init__(self):
            super().__init__()
            self.closed = False

        def close(self):
            self.closed = True

    client = ClosableS3()
    store = S3ObjectStore(Settings(), client=client)
    store.close()
    assert client.closed is True


def test_object_store_close_is_safe_for_clients_without_close():
    store = S3ObjectStore(Settings(), client=FakeS3())
    store.close()
