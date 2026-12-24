"""Preflight the public Bastet expert-labelled DeFi audit dataset.

The Drive folder is linked by the dataset maintainers. Download is ephemeral;
only metadata, source-file license inventory and aggregate label counts are
written as an artifact. No contract source, audit report, or private content is
committed or uploaded.
"""
from __future__ import annotations

import csv
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

FOLDER_ID = "1b3jp6SaNehX4ccZbrmbqeBUoXijXTOmz"
FOLDER_URL = f"https://drive.google.com/drive/folders/{FOLDER_ID}"
EXPECTED_DATASET_LICENSE = "CC BY-NC 4.0"
EXPECTED_ANNOTATION_PROTOCOL = "two-annotator independent labelling with discussion-based consensus"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inspect_csv(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        rows = 0
        labelled_rows = 0
        reviewed_status_counts: dict[str, int] = {}
        severity_counts: dict[str, int] = {}
        project_values: set[str] = set()
        tag_counts: dict[str, int] = {}
        subtag_counts: dict[str, int] = {}
        sample_properties: list[str] = []
        sample_repo_paths: list[str] = []
        tag_groups: dict[str, set[str]] = {}
        for row in reader:
            rows += 1
            if (row.get("tag") or "").strip() or (row.get("subtag") or "").strip():
                labelled_rows += 1
            for field in fields:
                key = field.lower().strip()
                value = (row.get(field) or "").strip()
                if not value:
                    continue
                if any(token in key for token in ("repo", "project", "protocol")):
                    project_values.add(value)
                if key == "tag":
                    tag_counts[value] = tag_counts.get(value, 0) + 1
                    repo = (row.get("repo_path") or "").strip()
                    for tag in (part.strip() for part in value.split(",")):
                        if tag and repo:
                            tag_groups.setdefault(tag, set()).add(repo)
                if key == "repo_path" and len(sample_repo_paths) < 20:
                    sample_repo_paths.append(value)
                if key == "subtag":
                    subtag_counts[value] = subtag_counts.get(value, 0) + 1
                if key == "reviewed_status":
                    reviewed_status_counts[value] = reviewed_status_counts.get(value, 0) + 1
                if key == "severity":
                    severity_counts[value] = severity_counts.get(value, 0) + 1
                if key == "property" and len(sample_properties) < 20:
                    sample_properties.append(value)
        return {
            "file": path.name, "rows": rows, "labelled_rows": labelled_rows,
            "columns": fields,
            "unique_project_or_repo_values": len(project_values),
            "reviewed_status_counts": dict(sorted(reviewed_status_counts.items())),
            "severity_counts": dict(sorted(severity_counts.items())),
            "tag_counts": dict(sorted(tag_counts.items())),
            "subtag_counts": dict(sorted(subtag_counts.items())),
            "sample_property_ids": sample_properties,
            "sample_repo_paths": sample_repo_paths,
            "tag_group_counts": {key: len(value) for key, value in sorted(tag_groups.items())},
        }

def inspect_zip(path: Path) -> dict[str, Any]:
    import re

    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        for member in members:
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise RuntimeError(f"unsafe archive member path: {member.filename}")
        suffix_counts: dict[str, int] = {}
        repo_roots: set[str] = set()
        root_license_paths: list[str] = []
        spdx_counts: dict[str, int] = {}
        sample_paths: list[str] = []
        repo_license_map: dict[str, str] = {}
        solidity_spdx_counts: dict[str, int] = {}
        solidity_spdx_by_repo: dict[str, dict[str, int]] = {}
        for member in members:
            parts = Path(member.filename).parts
            suffix = Path(member.filename).suffix.lower() or "[no extension]"
            suffix_counts[suffix] = suffix_counts.get(suffix, 0) + 1
            if len(parts) >= 2 and parts[0] == "repos":
                repo_roots.add(parts[1])
                if len(parts) == 3 and Path(parts[-1]).name.lower() in {
                    "license", "license.txt", "license.md", "copying", "notice", "notice.txt"
                }:
                    root_license_paths.append(member.filename)
                    if not member.is_dir() and member.file_size <= 1024 * 1024:
                        text = archive.read(member).decode("utf-8", "replace")[:16000]
                        matches = re.findall(
                            r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)", text
                        )
                        if matches:
                            license_value = sorted(set(matches))[0]
                            for identifier in set(matches):
                                spdx_counts[identifier] = spdx_counts.get(identifier, 0) + 1
                        else:
                            upper = text.upper()
                            license_value = (
                                "MIT" if "MIT LICENSE" in upper else
                                "APACHE-2.0" if "APACHE LICENSE" in upper else
                                "GPL" if "GNU GENERAL PUBLIC LICENSE" in upper else
                                "BSD" if "BSD LICENSE" in upper else
                                "UNCLASSIFIED"
                            )
                            spdx_counts[license_value] = spdx_counts.get(license_value, 0) + 1
                        repo_license_map[parts[1]] = license_value
            if suffix == ".sol" and member.file_size <= 2 * 1024 * 1024:
                with archive.open(member) as source:
                    header = source.read(4096).decode("utf-8", "replace")
                match = re.search(r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)", header)
                if match:
                    identifier = match.group(1)
                    solidity_spdx_counts[identifier] = solidity_spdx_counts.get(identifier, 0) + 1
                    if len(parts) >= 2 and parts[0] == "repos":
                        counts = solidity_spdx_by_repo.setdefault(parts[1], {})
                        counts[identifier] = counts.get(identifier, 0) + 1
            if suffix == ".sample" and len(sample_paths) < 30:
                sample_paths.append(member.filename)
        return {
            "file": path.name, "member_count": len(members),
            "uncompressed_bytes": sum(member.file_size for member in members),
            "suffix_counts": dict(sorted(suffix_counts.items())),
            "repo_count": len(repo_roots),
            "root_license_file_count": len(root_license_paths),
            "root_license_spdx_or_text_counts": dict(sorted(spdx_counts.items())),
            "root_license_map": dict(sorted(repo_license_map.items())),
            "solidity_file_spdx_counts": dict(sorted(solidity_spdx_counts.items())),
            "solidity_spdx_by_repo": {key: dict(sorted(value.items())) for key, value in sorted(solidity_spdx_by_repo.items())},
            "sample_file_examples": sorted(sample_paths),
            "solidity_source_count": sum(
                member.filename.lower().endswith(".sol") for member in members
            ),
        }

def main() -> None:
    import gdown

    output = Path("artifacts/bastet-preflight")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bastet-preflight-") as temporary:
        root = Path(temporary)
        downloaded = gdown.download_folder(
            url=FOLDER_URL, output=str(root), quiet=True,
            use_cookies=False, remaining_ok=True,
        )
        if not downloaded:
            raise RuntimeError("Bastet public Drive folder returned no files")
        files = sorted(Path(item) for item in downloaded if Path(item).is_file())
        if not files:
            raise RuntimeError("Bastet Drive folder contained no downloadable files")
        file_manifest = [
            {
                "relative_path": str(path.relative_to(root)),
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in files
        ]
        csv_reports = [inspect_csv(path) for path in files if path.suffix.lower() == ".csv"]
        zip_reports = [inspect_zip(path) for path in files if path.suffix.lower() == ".zip"]
        if not csv_reports or not zip_reports:
            raise RuntimeError("Bastet folder must contain both annotation CSV and source archive")
        license_files = [
            path.name for path in files
            if path.name.lower() in {"license", "license.txt", "license.md", "copying", "notice"}
        ]
        report = {
            "dataset": "Bastet: Fine-Grained Expert-Labeled DeFi Vulnerability Findings",
            "maintainer_repository": "https://github.com/OneSavieLabs/Bastet",
            "public_data_folder": FOLDER_URL,
            "paper": "https://arxiv.org/abs/2606.03387",
            "published_license": EXPECTED_DATASET_LICENSE,
            "published_annotation_protocol": EXPECTED_ANNOTATION_PROTOCOL,
            "published_counts": {
                "total_findings": 4402,
                "expert_annotated_findings": 849,
                "audit_reports": 394,
                "tags": 46,
                "subtags": 77,
                "annotators": "3+ white-hat experts; 2 annotators per finding",
            },
            "files": file_manifest,
            "csv_summaries": csv_reports,
            "zip_summaries": zip_reports,
            "license_notice_files_at_folder_root": license_files,
            "limitations": [
                "CC BY-NC 4.0 is non-commercial; this is an academic research use only.",
                "The dataset contains audit findings, not verified benign contracts; absence of a finding must never be treated as a negative label.",
                "Source code retains upstream licenses; each repository must be audited before extraction or redistribution.",
                "The full dataset's source and label structure must be confirmed by this preflight before designing a graph task.",
                "No raw contract source or audit report is uploaded as a CI artifact.",
            ],
        }
    report_path = output / "bastet-preflight.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
