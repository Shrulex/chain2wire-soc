"""Extract payload-free sequence windows from a classic PCAP file."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from shared.schemas import ApplicationProtocol, TransportProtocol
from services.wire_ml.features import FlowAnnotation, extract_flow_windows
from services.wire_ml.pcap import read_classic_pcap


def _load_annotations(path: Path | None) -> dict[str, FlowAnnotation]:
    if path is None:
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("annotation file must be a JSON object keyed by canonical flow key")
    annotations: dict[str, FlowAnnotation] = {}
    for key, value in raw.items():
        if not isinstance(value, dict):
            raise ValueError(f"annotation for {key!r} must be an object")
        transport = value.get("transport_protocol")
        app = value.get("application_protocol", "unknown")
        annotations[str(key)] = FlowAnnotation(
            transport_protocol=TransportProtocol(transport) if transport else None,
            application_protocol=ApplicationProtocol(app),
            source_label=value.get("source_label"),
            dataset_id=value.get("dataset_id"),
            group_id=value.get("group_id"),
            split=value.get("split"),
            target_label=value.get("target_label"),
        )
    return annotations


def extract(args: argparse.Namespace) -> None:
    capture_path = Path(args.pcap)
    packets, stats = read_classic_pcap(capture_path)
    annotations = _load_annotations(Path(args.annotations) if args.annotations else None)
    windows = extract_flow_windows(
        packets,
        capture_id=args.capture_id,
        scenario_id=args.scenario_id,
        window_size=args.window_size,
        stride=args.stride,
        annotations=annotations,
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for window in windows:
            handle.write(window.to_json() + "\n")

    digest = hashlib.sha256()
    with capture_path.open("rb") as capture_handle:
        for chunk in iter(lambda: capture_handle.read(1024 * 1024), b""):
            digest.update(chunk)
    pcap_sha = digest.hexdigest()
    manifest = {
        "feature_version": "0.1.0",
        "capture_id": args.capture_id,
        "scenario_id": args.scenario_id,
        "pcap_file_name": capture_path.name,
        "pcap_bytes": capture_path.stat().st_size,
        "pcap_sha256": pcap_sha,
        "packet_stats": {
            "total_records": stats.total_records,
            "parsed_packets": stats.parsed_packets,
            "skipped_non_ip": stats.skipped_non_ip,
            "skipped_unsupported_transport": stats.skipped_unsupported_transport,
            "skipped_fragments": stats.skipped_fragments,
            "skipped_malformed": stats.skipped_malformed,
        },
        "window_count": len(windows),
        "payload_policy": "packet payload bytes are not stored or decoded",
        "protocol_policy": "application protocol and QUIC require explicit annotation",
    }
    manifest_path = output.with_suffix(output.suffix + ".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    feature_parser = subparsers.add_parser("extract", help="extract flow windows from PCAP")
    feature_parser.add_argument("--pcap", required=True)
    feature_parser.add_argument("--capture-id", required=True)
    feature_parser.add_argument("--scenario-id", required=True)
    feature_parser.add_argument("--output", required=True)
    feature_parser.add_argument("--annotations")
    feature_parser.add_argument("--window-size", type=int, default=64)
    feature_parser.add_argument("--stride", type=int, default=32)
    feature_parser.set_defaults(handler=extract)
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
