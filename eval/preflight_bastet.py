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
        project_values: set[str] = set()
        tag_counts: dict[str, int] = {}
        subtag_counts: dict[str, int] = {}
        for row in reader:
            rows += 1
            for field in fields:
                key = field.lower().strip()
                value = (row.get(field) or "").strip()
                if not value:
                    continue
                if any(token in key for token in ("repo", "project", "protocol")):
                    project_values.add(value)
                if key in {"tag", "tags", "vulnerability_tag"}:
                    tag_counts[value] = tag_counts.get(value, 0) + 1
                if key in {"subtag", "subtags", "vulnerability_subtag"}:
                    subtag_counts[value] = subtag_counts.get(value, 0) + 1
        return {
            "file": path.name, "rows": rows, "columns": fields,
            "unique_project_or_repo_values": len(project_values),
            "tag_counts": dict(sorted(tag_counts.items())),
            "subtag_counts": dict(sorted(subtag_counts.items())),
        }


def inspect_zip(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        for member in members:
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise RuntimeError(f"unsafe archive member path: {member.filename}")
        suffix_counts: dict[str, int] = {}
        for member in members:
            suffix = Path(member.filename).suffix.lower() or "[no extension]"
            suffix_counts[suffix] = suffix_counts.get(suffix, 0) + 1
        license_names = [
            member.filename for member in members
            if Path(member.filename).name.lower() in {
                "license", "license.txt", "license.md", "copying", "notice", "notice.txt"
            }
        ]
        return {
            "file": path.name, "member_count": len(members),
            "uncompressed_bytes": sum(member.file_size for member in members),
            "suffix_counts": dict(sorted(suffix_counts.items())),
            "license_notice_paths": sorted(license_names),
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
