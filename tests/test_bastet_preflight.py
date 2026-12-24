import csv
from pathlib import Path
import zipfile

import pytest

from eval.preflight_bastet import inspect_csv, inspect_zip


def test_bastet_csv_audit_counts_tags_and_projects(tmp_path: Path):
    path = tmp_path / "dataset.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["repo", "tag", "subtag"])
        writer.writeheader()
        writer.writerow({"repo": "repo-a", "tag": "Access Control", "subtag": "Missing Check"})
        writer.writerow({"repo": "repo-a", "tag": "Access Control", "subtag": "Bad Condition"})
        writer.writerow({"repo": "repo-b", "tag": "Slippage", "subtag": "Missing Check"})
    result = inspect_csv(path)
    assert result["rows"] == 3
    assert result["unique_project_or_repo_values"] == 2
    assert result["tag_counts"]["Access Control"] == 2
    assert result["subtag_counts"]["Missing Check"] == 2


def test_bastet_zip_audit_counts_source_and_license_notices(tmp_path: Path):
    path = tmp_path / "repo.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("repos/repo/LICENSE", "MIT License")
        archive.writestr("repos/repo/src/Vault.sol", "SPDX-License-Identifier: MIT; contract Vault {}")
        archive.writestr("repos/repo/README.md", "readme")
    result = inspect_zip(path)
    assert result["solidity_source_count"] == 1
    assert result["root_license_file_count"] == 1
    assert result["root_license_spdx_or_text_counts"]["MIT"] == 1
    assert result["member_count"] == 3


def test_bastet_zip_audit_rejects_parent_traversal(tmp_path: Path):
    path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("../escape.sol", "contract Bad {}")
    with pytest.raises(RuntimeError, match="unsafe archive"):
        inspect_zip(path)
