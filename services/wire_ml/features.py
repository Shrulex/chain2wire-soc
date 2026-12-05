"""Payload-free encrypted-flow windows with explicit protocol annotation.

Application protocol labels are never inferred from a port number. QUIC is
only assigned when an upstream protocol dissector or trusted dataset annotation
explicitly identifies it; a UDP/443 tuple alone remains UDP/unknown.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from dataclasses import asdict, dataclass
from typing import Iterable, Mapping

from shared.schemas import ApplicationProtocol, TransportProtocol
from services.wire_ml.pcap import PacketObservation


FEATURE_VERSION = "0.1.0"
DEFAULT_WINDOW_SIZE = 64
DEFAULT_STRIDE = 32


@dataclass(frozen=True, slots=True)
class FlowAnnotation:
    transport_protocol: TransportProtocol | None = None
    application_protocol: ApplicationProtocol = ApplicationProtocol.UNKNOWN
    source_label: str | None = None
    dataset_id: str | None = None
    group_id: str | None = None
    split: str | None = None
    target_label: int | None = None


@dataclass(frozen=True, slots=True)
class FlowWindow:
    flow_id: str
    window_id: str
    capture_id: str
    scenario_id: str
    src_ip: str
    src_port: int
    dst_ip: str
    dst_port: int
    transport_protocol: str
    application_protocol: str
    feature_version: str
    window_index: int
    timestamp_start: float
    timestamp_end: float
    packet_count: int
    packet_size_signed_log: tuple[float, ...]
    inter_arrival_log_ms: tuple[float, ...]
    direction: tuple[float, ...]
    mask: tuple[float, ...]
    summary_features: dict[str, float]
    source_label: str | None = None
    dataset_id: str | None = None
    group_id: str | None = None
    split: str | None = None
    target_label: int | None = None

    def to_dict(self) -> dict:
        result = asdict(self)
        for key in (
            "packet_size_signed_log",
            "inter_arrival_log_ms",
            "direction",
            "mask",
        ):
            result[key] = list(result[key])
        return result

    def to_json(self) -> str:
        return json.dumps(
            self.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )


def canonical_flow_key(packet: PacketObservation) -> str:
    left = (packet.src_ip, packet.src_port)
    right = (packet.dst_ip, packet.dst_port)
    first, second = sorted((left, right))
    return (
        f"{packet.transport_protocol}|{first[0]}:{first[1]}|"
        f"{second[0]}:{second[1]}"
    )


def _flow_id(capture_id: str, flow_key: str) -> str:
    digest = hashlib.sha256(f"{capture_id}\0{flow_key}".encode()).hexdigest()
    return "flow-" + digest[:24]


def _percentile(values: list[float], quantile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def _summary_features(
    packet_lengths: list[int],
    iats_ms: list[float],
    directions: list[int],
) -> dict[str, float]:
    count = len(packet_lengths)
    total = sum(packet_lengths)
    source_bytes = sum(size for size, direction in zip(packet_lengths, directions) if direction > 0)
    destination_bytes = total - source_bytes
    duration = sum(iats_ms) / 1000.0
    mean_iat = statistics.fmean(iats_ms) if iats_ms else 0.0
    iat_std = statistics.pstdev(iats_ms) if len(iats_ms) > 1 else 0.0
    direction_changes = sum(
        1 for left, right in zip(directions, directions[1:]) if left != right
    )
    ratio = (
        source_bytes / destination_bytes
        if destination_bytes > 0
        else float(source_bytes > 0)
    )
    return {
        "packet_count": float(count),
        "total_bytes": float(total),
        "source_bytes": float(source_bytes),
        "destination_bytes": float(destination_bytes),
        "duration_seconds": float(duration),
        "mean_packet_bytes": float(statistics.fmean(packet_lengths) if count else 0.0),
        "p95_packet_bytes": float(_percentile([float(v) for v in packet_lengths], 0.95)),
        "mean_iat_ms": float(mean_iat),
        "p95_iat_ms": float(_percentile(iats_ms, 0.95)),
        "iat_coefficient_of_variation": float(
            iat_std / mean_iat if mean_iat > 0 else 0.0
        ),
        "direction_changes": float(direction_changes),
        "source_destination_byte_ratio": float(ratio),
        "packets_per_second": float(count / duration if duration > 0 else 0.0),
    }


def extract_flow_windows(
    packets: Iterable[PacketObservation],
    capture_id: str,
    scenario_id: str,
    *,
    window_size: int = DEFAULT_WINDOW_SIZE,
    stride: int = DEFAULT_STRIDE,
    annotations: Mapping[str, FlowAnnotation] | None = None,
) -> list[FlowWindow]:
    """Group bidirectional flows and create fixed-size masked packet windows.

    The first observed source endpoint defines the positive direction. Missing
    packet slots are zero-padded and masked. All sequence features derive only
    from packet metadata and lengths, not payload bytes.
    """
    if not capture_id or not scenario_id:
        raise ValueError("capture_id and scenario_id are required")
    if window_size < 2 or stride < 1:
        raise ValueError("window_size must be >=2 and stride must be positive")

    grouped: dict[str, list[PacketObservation]] = {}
    for packet in packets:
        if packet.packet_length_bytes <= 0:
            continue
        if not math.isfinite(packet.timestamp):
            raise ValueError("packet timestamp must be finite")
        if packet.transport_protocol not in {"tcp", "udp"}:
            raise ValueError(f"unsupported transport protocol: {packet.transport_protocol}")
        grouped.setdefault(canonical_flow_key(packet), []).append(packet)

    windows: list[FlowWindow] = []
    annotation_map = annotations or {}

    for flow_key, observations in sorted(grouped.items()):
        observations.sort(key=lambda item: item.timestamp)
        first = observations[0]
        initiator = (first.src_ip, first.src_port)
        responder = (first.dst_ip, first.dst_port)
        annotation = annotation_map.get(flow_key, FlowAnnotation())

        transport = annotation.transport_protocol or (
            TransportProtocol.TCP
            if first.transport_protocol == "tcp"
            else TransportProtocol.UDP
        )
        app_protocol = annotation.application_protocol
        if annotation.split not in {None, "train", "validation", "test"}:
            raise ValueError("annotation split must be train, validation, test, or None")
        if annotation.target_label not in {None, 0, 1}:
            raise ValueError("target_label must be 0, 1, or None")
        if annotation.target_label is not None and annotation.split is None:
            raise ValueError("target_label requires a preassigned train/validation/test split")

        lengths: list[int] = []
        directions: list[int] = []
        timestamps: list[float] = []
        for packet in observations:
            source_endpoint = (packet.src_ip, packet.src_port)
            destination_endpoint = (packet.dst_ip, packet.dst_port)
            if {source_endpoint, destination_endpoint} != {initiator, responder}:
                raise ValueError("flow grouping produced inconsistent endpoint tuples")
            direction_value = 1 if source_endpoint == initiator else -1
            lengths.append(packet.packet_length_bytes)
            directions.append(direction_value)
            timestamps.append(packet.timestamp)

        iats_ms = [0.0]
        iats_ms.extend(
            max(0.0, (right - left) * 1000.0)
            for left, right in zip(timestamps, timestamps[1:])
        )

        start = 0
        window_index = 0
        while start < len(observations):
            end = min(start + window_size, len(observations))
            if end - start < 2 and len(observations) > 1:
                break
            local_lengths = lengths[start:end]
            local_directions = directions[start:end]
            local_iats = iats_ms[start:end]
            if local_iats:
                local_iats[0] = 0.0
            values_size = [
                math.copysign(math.log1p(size), direction)
                for size, direction in zip(local_lengths, local_directions)
            ]
            values_iat = [math.log1p(value) for value in local_iats]
            mask = [1.0] * len(local_lengths)
            padding = window_size - len(local_lengths)
            if padding > 0:
                values_size.extend([0.0] * padding)
                values_iat.extend([0.0] * padding)
                local_directions.extend([0] * padding)
                mask.extend([0.0] * padding)

            local_summary = _summary_features(
                lengths[start:end],
                local_iats,
                directions[start:end],
            )
            flow_id = _flow_id(capture_id, flow_key)
            window_identity = (
                f"{flow_id}\0{window_index}\0{timestamps[start]:.9f}\0{timestamps[end - 1]:.9f}"
            )
            window_id = "window-" + hashlib.sha256(
                window_identity.encode()
            ).hexdigest()[:24]
            windows.append(
                FlowWindow(
                    flow_id=flow_id,
                    window_id=window_id,
                    capture_id=capture_id,
                    scenario_id=scenario_id,
                    src_ip=initiator[0],
                    src_port=initiator[1],
                    dst_ip=responder[0],
                    dst_port=responder[1],
                    transport_protocol=transport.value,
                    application_protocol=app_protocol.value,
                    feature_version=FEATURE_VERSION,
                    window_index=window_index,
                    timestamp_start=timestamps[start],
                    timestamp_end=timestamps[end - 1],
                    packet_count=len(local_lengths),
                    packet_size_signed_log=tuple(values_size),
                    inter_arrival_log_ms=tuple(values_iat),
                    direction=tuple(float(v) for v in local_directions),
                    mask=tuple(mask),
                    summary_features=local_summary,
                    source_label=annotation.source_label,
                    dataset_id=annotation.dataset_id,
                    group_id=annotation.group_id,
                    split=annotation.split,
                    target_label=annotation.target_label,
                )
            )
            if end == len(observations):
                break
            start += stride
            window_index += 1

    return windows
