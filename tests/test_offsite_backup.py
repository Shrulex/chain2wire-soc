from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest

from services.live.offsite_backup import OffsiteBackupError, OffsiteS3BackupPublisher


class MissingObject(Exception):
    def __init__(self) -> None:
        self.response = {
            "Error": {"Code": "NoSuchKey"},
            "ResponseMetadata": {"HTTPStatusCode": 404},
        }


class FakeS3:
    def __init__(self, *, versioning: str = "Enabled") -> None:
        self.versioning = versioning
        self.objects: dict[tuple[str, str], dict] = {}
        self.uploads = 0

    def get_bucket_versioning(self, *, Bucket: str) -> dict:
        return {"Status": self.versioning}

    def head_object(self, *, Bucket: str, Key: str) -> dict:
        found = self.objects.get((Bucket, Key))
        if found is None:
            raise MissingObject()
        return {
            "ContentLength": len(found["body"]),
            "Metadata": found["metadata"],
            "ServerSideEncryption": found["sse"],
            "SSEKMSKeyId": found["kms_key_id"],
            "VersionId": found["version_id"],
        }

    def upload_file(self, filename: str, bucket: str, key: str, *, ExtraArgs: dict) -> None:
        self.uploads += 1
        path = Path(filename)
        self.objects[(bucket, key)] = {
            "body": path.read_bytes(),
            "metadata": ExtraArgs["Metadata"],
            "sse": ExtraArgs["ServerSideEncryption"],
            "kms_key_id": ExtraArgs.get("SSEKMSKeyId"),
            "version_id": f"version-{self.uploads}",
        }

    def get_object(self, *, Bucket: str, Key: str, VersionId: str | None = None) -> dict:
        found = self.objects[(Bucket, Key)]
        assert VersionId == found["version_id"]
        return {"Body": io.BytesIO(found["body"])}


def make_publisher(client: FakeS3) -> OffsiteS3BackupPublisher:
    return OffsiteS3BackupPublisher(
        client,
        bucket="offsite-backups",
        prefix="chain2wire/live",
        live_storage_id="live-account-a",
        offsite_storage_id="backup-account-b",
        live_buckets=("live-raw", "live-evidence"),
    )


def make_archive(tmp_path: Path, content: bytes = b"age-encryption.org/v1\nunit-test-ciphertext") -> Path:
    archive = tmp_path / "snapshot.tar.gz.age"
    archive.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    Path(str(archive) + ".sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    return archive


def test_offsite_publish_uploads_ciphertext_and_sidecar_then_verifies_remote_bytes(tmp_path: Path):
    client = FakeS3()
    archive = make_archive(tmp_path)
    report = make_publisher(client).publish(archive)

    assert report["passed"] is True
    assert report["backup_kind"] == "age-encrypted"
    assert report["archive"]["verified"] is True
    assert report["checksum_sidecar"]["verified"] is True
    assert report["archive"]["version_id"] == "version-1"
    assert len(client.objects) == 2
    assert all(value["sse"] == "AES256" for value in client.objects.values())


def test_offsite_publish_is_idempotent_for_the_same_content_address(tmp_path: Path):
    client = FakeS3()
    archive = make_archive(tmp_path)
    publisher = make_publisher(client)

    first = publisher.publish(archive)
    second = publisher.publish(archive)

    assert first["archive"]["key"] == second["archive"]["key"]
    assert first["archive"]["sha256"] == second["archive"]["sha256"]
    assert client.uploads == 2


def test_offsite_publish_fails_closed_when_versioning_is_disabled(tmp_path: Path):
    archive = make_archive(tmp_path)
    publisher = make_publisher(FakeS3(versioning="Suspended"))

    with pytest.raises(OffsiteBackupError, match="versioning must be enabled"):
        publisher.publish(archive)


def test_offsite_publish_rejects_corrupt_sidecar_before_any_upload(tmp_path: Path):
    client = FakeS3()
    archive = make_archive(tmp_path)
    Path(str(archive) + ".sha256").write_text("0" * 64 + "  " + archive.name + "\n")

    with pytest.raises(OffsiteBackupError, match="sidecar does not match"):
        make_publisher(client).publish(archive)
    assert client.uploads == 0


def test_offsite_publisher_requires_separate_storage_identity_and_bucket():
    client = FakeS3()
    with pytest.raises(ValueError, match="must be distinct"):
        OffsiteS3BackupPublisher(
            client, bucket="offsite-backups", prefix="backup",
            live_storage_id="same", offsite_storage_id="same",
            live_buckets=("live-raw", "live-evidence"),
        )
    with pytest.raises(ValueError, match="must not be either"):
        OffsiteS3BackupPublisher(
            client, bucket="live-raw", prefix="backup",
            live_storage_id="live", offsite_storage_id="backup",
            live_buckets=("live-raw", "live-evidence"),
        )


def test_offsite_remote_corruption_is_detected_on_repeat_publish(tmp_path: Path):
    client = FakeS3()
    archive = make_archive(tmp_path)
    publisher = make_publisher(client)
    first = publisher.publish(archive)
    archive_key = first["archive"]["key"]
    client.objects[("offsite-backups", archive_key)]["body"] = b"tampered"

    with pytest.raises(OffsiteBackupError, match="metadata|read-back SHA-256"):
        publisher.publish(archive)


def test_offsite_publish_supports_dedicated_kms_key_and_verifies_it(tmp_path: Path):
    client = FakeS3()
    publisher = OffsiteS3BackupPublisher(
        client,
        bucket="offsite-backups",
        prefix="chain2wire/live",
        live_storage_id="live-account-a",
        offsite_storage_id="backup-account-b",
        live_buckets=("live-raw", "live-evidence"),
        server_side_encryption="aws:kms",
        kms_key_id="arn:aws:kms:ap-south-1:123456789012:key/example",
    )
    report = publisher.publish(make_archive(tmp_path))
    assert report["archive"]["server_side_encryption"] == "aws:kms"
    assert client.objects[("offsite-backups", report["archive"]["key"])]["kms_key_id"].endswith("key/example")


def test_offsite_publish_requires_a_real_version_id_for_each_artifact(tmp_path: Path):
    class MissingVersionIdS3(FakeS3):
        def head_object(self, *, Bucket: str, Key: str) -> dict:
            response = super().head_object(Bucket=Bucket, Key=Key)
            response["VersionId"] = None
            return response

    archive = make_archive(tmp_path)
    with pytest.raises(OffsiteBackupError, match="not protected by bucket versioning"):
        make_publisher(MissingVersionIdS3()).publish(archive)


def test_offsite_cli_refuses_non_live_mode_before_client_creation(monkeypatch):
    from services.live.offsite_backup import _build_publisher_from_env

    monkeypatch.setenv("SOC_MODE", "DEMO")
    with pytest.raises(RuntimeError, match="requires SOC_MODE=LIVE"):
        _build_publisher_from_env("offsite-backups", "chain2wire/live")


def test_offsite_publish_rejects_plaintext_even_with_a_matching_sidecar(tmp_path: Path):
    client = FakeS3()
    archive = tmp_path / "plain.dump"
    archive.write_bytes(b"not an age encrypted artifact")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    Path(str(archive) + ".sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")

    with pytest.raises(OffsiteBackupError, match="not an age-encrypted archive"):
        make_publisher(client).publish(archive)
    assert client.uploads == 0



def test_offsite_endpoint_allows_loopback_http_only_for_local_s3_integration(monkeypatch):
    from services.live.offsite_backup import _validate_endpoint

    _validate_endpoint("http://127.0.0.1:9000")
    _validate_endpoint("http://localhost:9000")
    _validate_endpoint("https://backup.example.invalid")
    with pytest.raises(RuntimeError, match="loopback local test endpoint"):
        _validate_endpoint("http://backup.example.invalid:9000")
    with pytest.raises(RuntimeError, match="loopback local test endpoint"):
        _validate_endpoint("http://192.0.2.10:9000")
    with pytest.raises(RuntimeError, match="loopback local test endpoint"):
        _validate_endpoint("http://user:pass@127.0.0.1:9000")
