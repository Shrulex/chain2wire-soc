from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.create_slsa_provenance import create_statement
from eval.verify_slsa_provenance import verify_statement


WORKFLOW_PATH = ".github/workflows/sigstore-source-provenance.yml"
REPOSITORY = "Shrulex/chain2wire-soc"
COMMIT = "a" * 40


def create_fixture(tmp_path: Path):
    archive = tmp_path / "chain2wire-source.tar.gz"
    archive.write_bytes(b"sample source archive bytes")
    statement = tmp_path / "chain2wire-source.intoto.jsonl"
    value = create_statement(
        archive,
        repository=REPOSITORY,
        commit=COMMIT,
        ref="refs/heads/main",
        workflow_path=WORKFLOW_PATH,
        event_name="push",
        run_id="123456",
        run_attempt="1",
        run_url=f"https://github.com/{REPOSITORY}/actions/runs/123456",
        started_on="2026-12-11T15:00:00Z",
    )
    statement.write_text(json.dumps(value) + "\n", encoding="utf-8")
    return archive, statement


def test_source_provenance_statement_binds_archive_commit_and_workflow(tmp_path):
    archive, statement = create_fixture(tmp_path)
    result = verify_statement(
        statement,
        archive,
        repository=REPOSITORY,
        commit=COMMIT,
        workflow_path=WORKFLOW_PATH,
    )
    assert result["status"] == "verified"
    assert result["sha256"] == __import__("hashlib").sha256(archive.read_bytes()).hexdigest()
    assert result["repository"] == REPOSITORY
    assert result["commit"] == COMMIT


def test_provenance_verifier_rejects_changed_archive_and_wrong_identity(tmp_path):
    archive, statement = create_fixture(tmp_path)
    archive.write_bytes(b"tampered source archive")
    with pytest.raises(ValueError, match="SHA-256"):
        verify_statement(
            statement,
            archive,
            repository=REPOSITORY,
            commit=COMMIT,
            workflow_path=WORKFLOW_PATH,
        )

    archive.write_bytes(b"sample source archive bytes")
    with pytest.raises(ValueError, match="workflow identity"):
        verify_statement(
            statement,
            archive,
            repository=REPOSITORY,
            commit=COMMIT,
            workflow_path=".github/workflows/other.yml",
        )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"ref": "refs/heads/feature/test"}, "refs/heads/main"),
        ({"commit": "deadbeef"}, "full Git SHA"),
        ({"repository": "not-a-repo"}, "OWNER/NAME"),
        ({"run_url": "https://example.com/actions/runs/123456"}, "matching HTTPS GitHub"),
        ({"started_on": "2026-12-11T15:00:00"}, "timezone offset"),
    ],
)
def test_provenance_generator_rejects_untrusted_context(tmp_path, changes, message):
    archive = tmp_path / "source.tar.gz"
    archive.write_bytes(b"source")
    options = {
        "repository": REPOSITORY,
        "commit": COMMIT,
        "ref": "refs/heads/main",
        "workflow_path": WORKFLOW_PATH,
        "event_name": "push",
        "run_id": "123456",
        "run_attempt": "1",
        "run_url": f"https://github.com/{REPOSITORY}/actions/runs/123456",
        "started_on": "2026-12-11T15:00:00Z",
    }
    options.update(changes)
    with pytest.raises(ValueError, match=message):
        create_statement(archive, **options)
