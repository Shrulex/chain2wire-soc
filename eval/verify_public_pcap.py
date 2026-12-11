"""Verify the pinned Zeek public DNS PCAP with the real PCAP importer.

The upstream trace is a tiny tcpdump capture used by Zeek documentation. It is
downloaded by CI from an immutable upstream commit, not stored in this repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import gzip
from pathlib import Path
from typing import Any

from services.ingestion.normalization import normalize_batch

UPSTREAM_COMMIT = "4e17f0215c79029b28318e5f56f12630d4170fdf"
UPSTREAM_PATH = "testing/btest/Traces/dns/tm1t.pcap"
UPSTREAM_GIT_BLOB_SHA1 = "2ba0b1aaa45152df0c4a12aafdbffdeadc434079"


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def verify_capture(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError(f"PCAP file does not exist: {file_path}")
    data = file_path.read_bytes()
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("reference PCAP exceeds the ingestion boundary")
    actual_object_id = git_blob_sha1(data)
    if actual_object_id != UPSTREAM_GIT_BLOB_SHA1:
        raise ValueError(
            "downloaded PCAP does not match the pinned upstream Git object; "
            f"expected {UPSTREAM_GIT_BLOB_SHA1}, received {actual_object_id}"
        )
    # Exercise the compressed upload path with the genuine pinned PCAP bytes.
    compressed_capture = gzip.compress(data, compresslevel=6, mtime=0)
    batch = normalize_batch(
        compressed_capture,
        file_format="auto",
        source_name="zeek-dns-tm1t.pcap.gz",
    )
    if not batch.events:
        raise ValueError("the public reference capture produced no network flow summaries")
    if any(event.category != "network" or event.action != "flow_summary" for event in batch.events):
        raise ValueError("the reference capture produced an unexpected normalized record type")
    packet_count = sum(int(event.attributes.get("packet_count", 0)) for event in batch.events)
    if packet_count < 1:
        raise ValueError("the public reference capture contains no parsed IP packets")
    protocols = sorted({
        str(event.protocol)
        for event in batch.events
        if event.protocol
    })
    report = {
        "status": "passed",
        "source_repository": "zeek/zeek",
        "source_commit": UPSTREAM_COMMIT,
        "source_path": UPSTREAM_PATH,
        "git_blob_sha1": actual_object_id,
        "input_bytes": len(data),\n        "upload_bytes_gzip": len(compressed_capture),\n        "transport_encoding": "gzip",
        "normalized_flow_count": len(batch.events),
        "parsed_packet_count": packet_count,
        "protocols": protocols,
        "packet_payload_persisted": False,
        "purpose": "real public reference capture parser integration; not detection evaluation",
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pcap", help="path to the already-downloaded pinned reference PCAP")
    parser.add_argument("--report", help="optional JSON report output path")
    args = parser.parse_args()
    result = verify_capture(args.pcap)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.report:
        output = Path(args.report)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
