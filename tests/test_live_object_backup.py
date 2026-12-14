from __future__ import annotations

import hashlib
import io
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

from services.live.object_backup import (
    LiveObjectArchive,
    ObjectArchiveError,
)


RAW_BUCKET = "chain2wire-live-raw"
EVIDENCE_BUCKET = "chain2wire-live-evidence"


class MissingObject(Exception):
    response = {"Error": {"Code": "404"}}


class FakeS3:
    def __init__(self):
        self.objects: dict[tuple[str, str], tuple[bytes, dict[str, str], str]] = {}
        self.put_calls = 0
        self.page_size = 1

    def seed(self, bucket: str, role: str, body: bytes, *, tenant: str = "LIVE") -> tuple[str, str]:
        digest = hashlib.sha256(body).hexdigest()
        prefix = "LIVE/raw/sha256/" if role == "raw" else "LIVE/evidence/sha256/"
        key = f"{prefix}{digest[:2]}/{digest}"
        self.objects[(bucket, key)] = (body, {"sha256": digest, "tenant": tenant}, "application/octet-stream")
        return bucket, key

    def list_objects_v2(self, *, Bucket, Prefix, MaxKeys, ContinuationToken=None):
        selected = [
            {"Key": key, "Size": len(value[0])}
            for (bucket, key), value in sorted(self.objects.items())
            if bucket == Bucket and key.startswith(Prefix)
        ]
        offset = int(ContinuationToken or "0")
        page = selected[offset:offset + min(MaxKeys, self.page_size)]
        next_offset = offset + len(page)
        truncated = next_offset < len(selected)
        result = {"Contents": page, "IsTruncated": truncated}
        if truncated:
            result["NextContinuationToken"] = str(next_offset)
        return result

    def head_object(self, *, Bucket, Key):
        try:
            body, metadata, content_type = self.objects[(Bucket, Key)]
        except KeyError as exc:
            raise MissingObject() from exc
        return {"ContentLength": len(body), "Metadata": metadata, "ContentType": content_type}

    def get_object(self, *, Bucket, Key):
        try:
            body = self.objects[(Bucket, Key)][0]
        except KeyError as exc:
            raise MissingObject() from exc
        return {"Body": io.BytesIO(body)}

    def put_object(self, *, Bucket, Key, Body, ContentLength, ContentType, Metadata, **kwargs):
        data = Body.read()
        assert len(data) == ContentLength
        self.objects[(Bucket, Key)] = (data, Metadata, ContentType)
        self.put_calls += 1
        return {}


def _archive(client: FakeS3, age_binary: str) -> LiveObjectArchive:
    return LiveObjectArchive(
        client,
        raw_bucket=RAW_BUCKET,
        evidence_bucket=EVIDENCE_BUCKET,
        age_binary=age_binary,
        max_objects=50,
        max_object_bytes=1024 * 1024,
        max_total_bytes=4 * 1024 * 1024,
        max_archive_bytes=5 * 1024 * 1024,
    )


def _fake_age(tmp_path: Path) -> str:
    binary = tmp_path / "fake-age"
    binary.write_text(
        """#!/bin/sh
set -eu
operation="$1"
shift
case "$operation" in
  --encrypt)
    [ "$1" = "--recipient" ]
    shift 2
    cat
    ;;
  --decrypt)
    [ "$1" = "--identity" ]
    identity="$2"
    shift 2
    if grep -q 'WRONG-IDENTITY' "$identity"; then
      echo 'synthetic age identity mismatch' >&2
      exit 9
    fi
    cat
    ;;
  *)
    echo 'unsupported fake age operation' >&2
    exit 10
    ;;
esac
""",
        encoding="utf-8",
    )
    binary.chmod(0o700)
    return str(binary)


def _identity(tmp_path: Path, name: str = "identity.txt", content: str = "TEST-IDENTITY") -> Path:
    path = tmp_path / name
    path.write_text(content + "\n", encoding="ascii")
    path.chmod(0o600)
    return path


def test_backup_is_encrypted_bounded_and_contains_only_canonical_live_prefixes(tmp_path):
    client = FakeS3()
    client.seed(RAW_BUCKET, "raw", b"raw event one")
    client.seed(EVIDENCE_BUCKET, "evidence", b"evidence one")
    client.seed(RAW_BUCKET, "raw", b"raw event two")
    demo_body = b"not a live object"
    demo_digest = hashlib.sha256(demo_body).hexdigest()
    demo_key = f"DEMO/raw/sha256/{demo_digest[:2]}/{demo_digest}"
    client.objects[(RAW_BUCKET, demo_key)] = (
        demo_body, {"sha256": demo_digest, "tenant": "DEMO"}, "application/octet-stream"
    )

    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "live-objects.tar.gz.age"
    report = archive.backup(recipient="age1" + "a" * 58, output_path=output)

    assert report["passed"] is True
    assert report["object_count"] == 3
    assert report["raw_objects"] == 2
    assert report["evidence_objects"] == 1
    assert output.stat().st_mode & 0o777 == 0o600
    assert Path(str(output) + ".sha256").stat().st_mode & 0o777 == 0o600
    sidecar = Path(str(output) + ".sha256").read_text(encoding="ascii")
    assert report["sha256"] in sidecar

    # The fake age command is a pass-through for archive-format inspection.
    with tarfile.open(output, "r:gz") as stream:
        members = stream.getmembers()
        assert members[0].name == "manifest.json"
        manifest = json.load(stream.extractfile(members[0]))
    assert manifest["schema"] == "chain2wire-live-object-archive/v1"
    assert {entry["role"] for entry in manifest["entries"]} == {"raw", "evidence"}
    assert all(entry["key"].startswith("LIVE/") for entry in manifest["entries"])


def test_restore_preflights_then_additively_restores_and_is_idempotent(tmp_path):
    client = FakeS3()
    raw_ref = client.seed(RAW_BUCKET, "raw", b"raw source")
    evidence_ref = client.seed(EVIDENCE_BUCKET, "evidence", b"evidence source")
    archive = _archive(client, _fake_age(tmp_path))
    identity = _identity(tmp_path)
    output = tmp_path / "snapshot.age"
    archive.backup(recipient="age1" + "b" * 58, output_path=output)

    del client.objects[raw_ref]
    first = archive.restore(backup_path=output, identity_file=identity)
    assert first["restored_objects"] == 1
    assert first["already_present_objects"] == 1
    assert client.objects[raw_ref][0] == b"raw source"
    assert client.objects[evidence_ref][0] == b"evidence source"

    prior_puts = client.put_calls
    second = archive.restore(backup_path=output, identity_file=identity)
    assert second["restored_objects"] == 0
    assert second["already_present_objects"] == 2
    assert client.put_calls == prior_puts


def test_wrong_identity_fails_before_any_destination_write(tmp_path):
    client = FakeS3()
    raw_ref = client.seed(RAW_BUCKET, "raw", b"raw source")
    evidence_ref = client.seed(EVIDENCE_BUCKET, "evidence", b"evidence source")
    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "snapshot.age"
    archive.backup(recipient="age1" + "c" * 58, output_path=output)

    client.objects.clear()
    wrong_identity = _identity(tmp_path, "wrong.txt", "WRONG-IDENTITY")
    before = client.put_calls
    with pytest.raises(ObjectArchiveError, match="decryption/authentication failed"):
        archive.restore(backup_path=output, identity_file=wrong_identity)
    assert client.put_calls == before
    assert raw_ref not in client.objects
    assert evidence_ref not in client.objects


def test_bad_ciphertext_checksum_fails_before_any_destination_write(tmp_path):
    client = FakeS3()
    client.seed(RAW_BUCKET, "raw", b"raw source")
    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "snapshot.age"
    archive.backup(recipient="age1" + "d" * 58, output_path=output)
    output.write_bytes(output.read_bytes() + b"tamper")
    client.objects.clear()
    before = client.put_calls

    with pytest.raises(ObjectArchiveError, match="SHA-256 sidecar"):
        archive.restore(backup_path=output, identity_file=_identity(tmp_path))
    assert client.put_calls == before
    assert not client.objects


def test_backup_rejects_corrupted_content_addressed_s3_bytes(tmp_path):
    client = FakeS3()
    bucket, key = client.seed(RAW_BUCKET, "raw", b"original")
    body, metadata, content_type = client.objects[(bucket, key)]
    client.objects[(bucket, key)] = (b"tampered", metadata, content_type)
    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "must-not-publish.age"

    with pytest.raises(ObjectArchiveError, match="SHA-256"):
        archive.backup(recipient="age1" + "e" * 58, output_path=output)
    assert not output.exists()
    assert not Path(str(output) + ".sha256").exists()


def test_backup_refuses_to_overwrite_existing_archive_or_sidecar(tmp_path):
    client = FakeS3()
    client.seed(RAW_BUCKET, "raw", b"raw")
    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "exists.age"
    output.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        archive.backup(recipient="age1" + "f" * 58, output_path=output)
    assert output.read_bytes() == b"existing"


def test_restore_rejects_insecure_age_identity_permissions(tmp_path):
    client = FakeS3()
    client.seed(RAW_BUCKET, "raw", b"raw")
    archive = _archive(client, _fake_age(tmp_path))
    output = tmp_path / "snapshot.age"
    archive.backup(recipient="age1" + "g" * 58, output_path=output)
    identity = _identity(tmp_path)
    identity.chmod(0o644)

    with pytest.raises(ValueError, match="not be accessible"):
        archive.restore(backup_path=output, identity_file=identity)


@pytest.mark.skipif(
    shutil.which("age") is None or shutil.which("age-keygen") is None,
    reason="real age and age-keygen are installed in the dedicated CI crypto job",
)
def test_real_age_cli_encrypts_authenticates_and_restores_snapshot(tmp_path):
    client = FakeS3()
    raw_ref = client.seed(RAW_BUCKET, "raw", b"real age raw object")
    client.seed(EVIDENCE_BUCKET, "evidence", b"real age evidence")
    identity = tmp_path / "age-identity.txt"
    generated = subprocess.run(
        [shutil.which("age-keygen"), "-o", str(identity)],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert generated.returncode == 0, generated.stderr
    identity.chmod(0o600)
    public_line = next(line for line in identity.read_text().splitlines() if line.startswith("# public key: "))
    recipient = public_line.split(":", 1)[1].strip()

    archive = _archive(client, shutil.which("age"))
    output = tmp_path / "real-age-snapshot.tar.gz.age"
    report = archive.backup(recipient=recipient, output_path=output)
    assert report["passed"] is True
    client.objects.clear()

    wrong_identity = tmp_path / "wrong-age-identity.txt"
    wrong_generated = subprocess.run(
        [shutil.which("age-keygen"), "-o", str(wrong_identity)],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert wrong_generated.returncode == 0, wrong_generated.stderr
    wrong_identity.chmod(0o600)
    before = client.put_calls
    with pytest.raises(ObjectArchiveError, match="decryption/authentication failed"):
        archive.restore(backup_path=output, identity_file=wrong_identity)
    assert client.put_calls == before
    assert not client.objects

    restored = archive.restore(backup_path=output, identity_file=identity)
    assert restored["restored_objects"] == 2
    assert raw_ref in client.objects
