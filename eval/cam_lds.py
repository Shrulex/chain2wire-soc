"""Bounded, non-extracting acquisition preflight for CAM-LDS scenario archives.

This tool inventories a pinned public attack-manifestation dataset. It does not
train a model, infer benign labels, or claim detection effectiveness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_MEMBERS = 250_000
MAX_MEMBER_BYTES = 128 * 1024 * 1024
MAX_TOTAL_EXPANDED_BYTES = 3 * 1024 * 1024 * 1024
MAX_ATTACKMATE_BYTES = 20 * 1024 * 1024
SCENARIO_RE = re.compile(r"^scenario_(\d+)(?:_(.*))?$", re.IGNORECASE)


def file_digests(path: Path) -> dict[str, str]:
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            md5.update(chunk)
    return {"sha256": sha256.hexdigest(), "md5": md5.hexdigest()}


def _safe_member_name(raw_name: str) -> str:
    if not raw_name or "\x00" in raw_name or "\\" in raw_name:
        raise ValueError(f"unsafe archive member name: {raw_name!r}")
    if raw_name.startswith("/") or re.match(r"^[A-Za-z]:", raw_name):
        raise ValueError(f"absolute archive member path is forbidden: {raw_name!r}")
    segments = raw_name.split("/")
    if any(part in ("", ".", "..") for part in segments):
        raise ValueError(f"traversal or non-canonical archive member path: {raw_name!r}")
    path = PurePosixPath(raw_name)
    return path.as_posix()


def inventory_archive(
    archive_path: str | Path,
    *,
    expected_md5: str,
    require_attackmate: bool = True,
) -> dict[str, Any]:
    path = Path(archive_path)
    if not path.is_file():
        raise ValueError(f"archive does not exist: {path}")
    size = path.stat().st_size
    if size <= 0 or size > MAX_ARCHIVE_BYTES:
        raise ValueError(f"archive size must be between 1 byte and {MAX_ARCHIVE_BYTES} bytes")

    digests = file_digests(path)
    if not re.fullmatch(r"[0-9a-fA-F]{32}", expected_md5):
        raise ValueError("expected_md5 must be a 32-character hexadecimal digest")
    if digests["md5"].lower() != expected_md5.lower():
        raise ValueError("archive MD5 does not match the pinned Zenodo record")

    if not zipfile.is_zipfile(path):
        raise ValueError("dataset archive is not a valid ZIP file")

    member_count = 0
    total_expanded = 0
    extensions: Counter[str] = Counter()
    top_levels: Counter[str] = Counter()
    scenario_roots: set[str] = set()
    technique_ids: set[str] = set()
    attackmate_names: list[str] = []
    log_candidates = 0
    duplicate_names: set[str] = set()
    seen_names: set[str] = set()

    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise ValueError(f"archive exceeds member limit ({MAX_MEMBERS})")
        for info in infos:
            name = _safe_member_name(info.filename.rstrip("/") if info.is_dir() else info.filename)
            if name in seen_names:
                duplicate_names.add(name)
            seen_names.add(name)
            mode = (info.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise ValueError(f"symbolic link member is forbidden: {name}")
            if info.flag_bits & 0x1:
                raise ValueError(f"encrypted ZIP member is unsupported: {name}")
            if info.is_dir():
                continue
            member_count += 1
            if info.file_size < 0 or info.file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"member exceeds expanded-size limit: {name}")
            total_expanded += info.file_size
            if total_expanded > MAX_TOTAL_EXPANDED_BYTES:
                raise ValueError("archive exceeds total expanded-size limit")
            if info.file_size > 1024 * 1024 and info.compress_size == 0:
                raise ValueError(f"invalid compression metadata: {name}")
            if info.compress_size > 0 and info.file_size / info.compress_size > 1500:
                raise ValueError(f"suspicious compression ratio: {name}")

            parts = PurePosixPath(name).parts
            if parts:
                top_levels[parts[0]] += 1
            for part in parts:
                match = SCENARIO_RE.match(part)
                if match:
                    scenario_roots.add(part)
            technique_ids.update(re.findall(r"\bT\d{4}(?:\.\d{3})?\b", name))
            suffix = Path(name).suffix.lower() or "[no-extension]"
            extensions[suffix] += 1
            lower = name.lower()
            if lower.endswith("/attackmate.json") or lower == "attacker/logs/attackmate.json":
                attackmate_names.append(name)
            if suffix in {".json", ".jsonl", ".csv", ".tsv", ".log", ".xml", ".evtx"}:
                log_candidates += 1

        if duplicate_names:
            sample = sorted(duplicate_names)[:5]
            raise ValueError(f"duplicate normalized ZIP member paths detected: {sample}")
        if require_attackmate and not attackmate_names:
            raise ValueError("scenario archive is missing attacker/logs/attackmate.json")

        attackmate_summary = None
        if attackmate_names:
            if len(attackmate_names) != 1:
                raise ValueError("expected exactly one attackmate.json ground-truth file")
            info = archive.getinfo(attackmate_names[0])
            if info.file_size > MAX_ATTACKMATE_BYTES:
                raise ValueError("attackmate.json exceeds bounded metadata read limit")
            raw = archive.read(info)
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValueError("attackmate.json is not valid UTF-8") from exc
            try:
                ground_truth = json.loads(text)
                records = ground_truth if isinstance(ground_truth, list) else [ground_truth]
                encoding = "json"
            except json.JSONDecodeError:
                records = []
                for line_number, line in enumerate(text.splitlines(), start=1):
                    if not line.strip():
                        continue
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        raise ValueError(
                            f"attackmate.json is neither JSON nor valid JSONL (line {line_number})"
                        ) from exc
                if not records:
                    raise ValueError("attackmate.json contains no JSON records")
                encoding = "jsonl"
            if any(not isinstance(record, dict) for record in records):
                raise ValueError("attackmate.json records must be JSON objects")
            keys = sorted({key for record in records for key in record.keys()})[:100]
            first_record = records[0]
            attackmate_summary = {
                "member": attackmate_names[0],
                "encoding": encoding,
                "record_count": len(records),
                "top_level_keys": keys,
                "first_record_keys": sorted(first_record.keys())[:100],
                "first_record_value_types": {
                    key: type(first_record[key]).__name__
                    for key in sorted(first_record.keys())[:100]
                },
                "raw_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }

        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"ZIP CRC verification failed for member: {bad_member}")

    return {
        "dataset_id": "cam-lds-v2",
        "dataset_release": "Zenodo record 18861762, version v2",
        "dataset_kind": "controlled_attack_testbed_manifestations",
        "source_archive": path.name,
        "archive_bytes": size,
        "archive_sha256": digests["sha256"],
        "archive_md5_verified": True,
        "member_count": member_count,
        "expanded_bytes": total_expanded,
        "top_level_member_counts": dict(sorted(top_levels.items())),
        "file_extensions": dict(sorted(extensions.items())),
        "candidate_log_file_count": log_candidates,
        "scenario_roots": sorted(scenario_roots),
        "mitre_technique_ids_in_paths": sorted(technique_ids),
        "attackmate_ground_truth": attackmate_summary,
        "limitations": [
            "Controlled testbed attack manifestations, not independently collected enterprise telemetry.",
            "Publisher states that no normal/benign user behaviour simulation was active.",
            "Do not estimate false-positive rate, specificity or benign detection rate from this dataset.",
            "Technique/step labels are attack-execution context and require careful event mapping; duplicated manifestations are not independent samples.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", action="append", required=True, metavar="PATH=EXPECTED_MD5",
        help="Pinned scenario ZIP and its Zenodo-listed MD5; repeat for multiple scenario runs.",
    )
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    reports = []
    for item in args.archive:
        if "=" not in item:
            parser.error("--archive must use PATH=EXPECTED_MD5")
        archive_path, expected_md5 = item.rsplit("=", 1)
        reports.append(inventory_archive(archive_path, expected_md5=expected_md5))

    scenario_ids = [Path(report["source_archive"]).stem for report in reports]
    if len(set(scenario_ids)) != len(scenario_ids):
        raise SystemExit("duplicate scenario archive supplied; independent run groups are required")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "preflight_version": "cam-lds-acquisition-0.1.0",
        "status": "acquisition_preflight_passed",
        "archives": reports,
        "independent_run_groups": scenario_ids,
        "evaluation_boundary": "Attack-manifestation/technique-context study only; no benign-class or FPR claims.",
    }
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "archive_count": len(reports),
        "scenario_archives": scenario_ids,
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
