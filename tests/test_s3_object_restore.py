from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from eval.verify_s3_object_restore import (
    expected_evidence_key,
    expected_raw_key,
    validate_live_raw_reference,
)
from eval.s3_object_restore_worker import (
    evidence_key_for_sha,
    raw_key_for_sha,
)


def test_s3_restore_keys_are_content_addressed_and_mode_scoped():
    digest = hashlib.sha256(b"chain2wire synthetic evidence").hexdigest()
    assert expected_raw_key(digest) == f"LIVE/raw/sha256/{digest[:2]}/{digest}"
    assert expected_evidence_key(digest) == f"LIVE/evidence/sha256/{digest[:2]}/{digest}"
    assert raw_key_for_sha(digest) == expected_raw_key(digest)
    assert evidence_key_for_sha(digest) == expected_evidence_key(digest)


@pytest.mark.parametrize(
    "sha256",
    ["", "a" * 63, "g" * 64, "../" + "a" * 64, "A" * 64],
)
def test_s3_restore_key_rejects_invalid_digest(sha256: str):
    with pytest.raises(ValueError):
        expected_raw_key(sha256)
    with pytest.raises(ValueError):
        expected_evidence_key(sha256)


def test_live_raw_reference_requires_bucket_canonical_key_and_size():
    payload = b"synthetic raw telemetry"
    digest = hashlib.sha256(payload).hexdigest()
    reference = {
        "bucket": "chain2wire-live-raw",
        "key": expected_raw_key(digest),
        "sha256": digest,
        "size_bytes": len(payload),
    }
    assert validate_live_raw_reference(
        reference,
        expected_bucket="chain2wire-live-raw",
    ) == (expected_raw_key(digest), digest, len(payload))


def test_live_raw_reference_rejects_cross_tenant_bucket_or_prefix():
    payload = b"synthetic raw telemetry"
    digest = hashlib.sha256(payload).hexdigest()
    reference = {
        "bucket": "chain2wire-demo-raw",
        "key": expected_raw_key(digest).replace("LIVE/", "DEMO/"),
        "sha256": digest,
        "size_bytes": len(payload),
    }
    with pytest.raises(ValueError):
        validate_live_raw_reference(
            reference,
            expected_bucket="chain2wire-live-raw",
        )


@pytest.mark.parametrize("size_bytes", [0, -1, 10_485_761, True, "24"])
def test_live_raw_reference_rejects_invalid_or_oversized_size(size_bytes):
    payload = b"synthetic raw telemetry"
    digest = hashlib.sha256(payload).hexdigest()
    reference = {
        "bucket": "chain2wire-live-raw",
        "key": expected_raw_key(digest),
        "sha256": digest,
        "size_bytes": size_bytes,
    }
    with pytest.raises(ValueError):
        validate_live_raw_reference(
            reference,
            expected_bucket="chain2wire-live-raw",
        )


def test_dual_runtime_workflow_runs_s3_restore_after_live_ingestion():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/dual-runtime-compose-integration.yml"
    ).read_text(encoding="utf-8")
    assert "eval/verify_s3_object_restore.py" in workflow
    assert "eval/s3_object_restore_worker.py" in workflow
    assert "tests/test_s3_object_restore.py" in workflow
    assert workflow.index("python -m eval.verify_compose_runtime live") < workflow.index(
        "python -m eval.verify_s3_object_restore"
    )
