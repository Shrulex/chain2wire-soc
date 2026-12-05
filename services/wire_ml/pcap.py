"""Minimal classic-PCAP reader for Ethernet IPv4/IPv6 TCP/UDP metadata.

Only link, network, and transport headers are inspected. Packet payloads are
not decoded or included in returned observations.
"""
from __future__ import annotations

import ipaddress
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO


MAGIC = {
    b"\xd4\xc3\xb2\xa1": ("<", 1_000_000),
    b"\xa1\xb2\xc3\xd4": (">", 1_000_000),
    b"\x4d\x3c\xb2\xa1": ("<", 1_000_000_000),
    b"\xa1\xb2\x3c\x4d": (">", 1_000_000_000),
}
MAX_CAPTURED_FRAME_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class PacketObservation:
    timestamp: float
    src_ip: str
    src_port: int
    dst_ip: str
    dst_port: int
    transport_protocol: str
    packet_length_bytes: int


@dataclass(slots=True)
class PcapReadStats:
    total_records: int = 0
    parsed_packets: int = 0
    skipped_non_ip: int = 0
    skipped_unsupported_transport: int = 0
    skipped_fragments: int = 0
    skipped_malformed: int = 0


ParsedPacket = tuple[str, str, int, int, str, int]
ParseOutcome = tuple[ParsedPacket | None, str | None]


def _read_exact(handle: BinaryIO, size: int, context: str) -> bytes:
    data = handle.read(size)
    if len(data) != size:
        raise ValueError(f"truncated PCAP {context}")
    return data


def _parse_ports(
    frame: bytes,
    offset: int,
    protocol_number: int,
    src_ip: str,
    dst_ip: str,
    packet_length: int,
    transport_length: int,
) -> ParseOutcome:
    if protocol_number == 6:
        protocol = "tcp"
        minimum_header = 20
    elif protocol_number == 17:
        protocol = "udp"
        minimum_header = 8
    else:
        return None, "unsupported_transport"

    if (
        packet_length <= 0
        or transport_length < minimum_header
        or len(frame) < offset + minimum_header
    ):
        return None, "malformed"

    src_port, dst_port = struct.unpack("!HH", frame[offset:offset + 4])
    if src_port == 0 or dst_port == 0:
        return None, "malformed"

    if protocol == "tcp":
        tcp_header_length = (frame[offset + 12] >> 4) * 4
        if (
            tcp_header_length < 20
            or tcp_header_length > transport_length
            or len(frame) < offset + tcp_header_length
        ):
            return None, "malformed"
    else:
        udp_length = struct.unpack("!H", frame[offset + 4:offset + 6])[0]
        if udp_length < 8 or udp_length > transport_length:
            return None, "malformed"

    return (
        src_ip,
        dst_ip,
        int(src_port),
        int(dst_port),
        protocol,
        int(packet_length),
    ), None


def _parse_ipv4(
    frame: bytes, offset: int, original_frame_length: int
) -> ParseOutcome:
    if len(frame) < offset + 20:
        return None, "malformed"
    version_ihl = frame[offset]
    if version_ihl >> 4 != 4:
        return None, "malformed"
    header_length = (version_ihl & 0x0F) * 4
    if header_length < 20 or len(frame) < offset + header_length:
        return None, "malformed"
    total_length = struct.unpack("!H", frame[offset + 2:offset + 4])[0]
    if (
        total_length < header_length
        or total_length > original_frame_length - offset
    ):
        return None, "malformed"

    fragment_field = struct.unpack("!H", frame[offset + 6:offset + 8])[0]
    fragment_offset = fragment_field & 0x1FFF
    more_fragments = bool(fragment_field & 0x2000)
    if fragment_offset != 0 or more_fragments:
        return None, "fragment"

    protocol_number = frame[offset + 9]
    src_ip = str(ipaddress.IPv4Address(frame[offset + 12:offset + 16]))
    dst_ip = str(ipaddress.IPv4Address(frame[offset + 16:offset + 20]))
    transport_offset = offset + header_length
    transport_length = total_length - header_length
    return _parse_ports(
        frame,
        transport_offset,
        protocol_number,
        src_ip,
        dst_ip,
        total_length,
        transport_length,
    )


def _parse_ipv6(
    frame: bytes, offset: int, original_frame_length: int
) -> ParseOutcome:
    if len(frame) < offset + 40 or frame[offset] >> 4 != 6:
        return None, "malformed"
    payload_length = struct.unpack("!H", frame[offset + 4:offset + 6])[0]
    packet_length = 40 + payload_length
    if packet_length > original_frame_length - offset:
        return None, "malformed"
    next_header = frame[offset + 6]
    src_ip = str(ipaddress.IPv6Address(frame[offset + 8:offset + 24]))
    dst_ip = str(ipaddress.IPv6Address(frame[offset + 24:offset + 40]))
    cursor = offset + 40
    end = cursor + payload_length

    # Walk bounded common extension headers without inspecting application data.
    extension_count = 0
    while next_header in {0, 43, 44, 60, 51}:
        extension_count += 1
        if extension_count > 16:
            return None, "malformed"
        if next_header == 44:  # Fragment header
            if len(frame) < cursor + 8 or end < cursor + 8:
                return None, "malformed"
            fragment = struct.unpack("!H", frame[cursor + 2:cursor + 4])[0]
            if (fragment >> 3) != 0 or (fragment & 1):
                return None, "fragment"
            next_header = frame[cursor]
            cursor += 8
        elif next_header == 51:  # Authentication header
            if len(frame) < cursor + 2 or end < cursor + 2:
                return None, "malformed"
            header_size = (frame[cursor + 1] + 2) * 4
            if header_size < 8 or cursor + header_size > end:
                return None, "malformed"
            next_header = frame[cursor]
            cursor += header_size
        else:
            if len(frame) < cursor + 2 or end < cursor + 2:
                return None, "malformed"
            header_size = (frame[cursor + 1] + 1) * 8
            if header_size < 8 or cursor + header_size > end:
                return None, "malformed"
            next_header = frame[cursor]
            cursor += header_size
        if cursor > end or cursor > len(frame):
            return None, "malformed"

    transport_length = end - cursor
    return _parse_ports(
        frame,
        cursor,
        next_header,
        src_ip,
        dst_ip,
        packet_length,
        transport_length,
    )


def _parse_ethernet(frame: bytes, original_frame_length: int) -> ParseOutcome:
    if len(frame) < 14:
        return None, "malformed"
    ether_type = struct.unpack("!H", frame[12:14])[0]
    offset = 14

    # VLAN/QinQ tags can be stacked.
    while ether_type in {0x8100, 0x88A8, 0x9100}:
        if len(frame) < offset + 4:
            return None, "malformed"
        ether_type = struct.unpack("!H", frame[offset + 2:offset + 4])[0]
        offset += 4

    if ether_type == 0x0800:
        return _parse_ipv4(frame, offset, original_frame_length)
    if ether_type == 0x86DD:
        return _parse_ipv6(frame, offset, original_frame_length)
    return None, "non_ip"


def _increment_skip(stats: PcapReadStats, reason: str | None) -> None:
    attribute = {
        "non_ip": "skipped_non_ip",
        "unsupported_transport": "skipped_unsupported_transport",
        "fragment": "skipped_fragments",
        "malformed": "skipped_malformed",
    }.get(reason or "malformed", "skipped_malformed")
    setattr(stats, attribute, getattr(stats, attribute) + 1)


def read_classic_pcap(path: str | Path) -> tuple[list[PacketObservation], PcapReadStats]:
    """Read supported packets and return metadata-only observations plus counters."""
    pcap_path = Path(path)
    observations: list[PacketObservation] = []
    stats = PcapReadStats()

    with pcap_path.open("rb") as handle:
        global_header = _read_exact(handle, 24, "global header")
        magic = global_header[:4]
        if magic not in MAGIC:
            raise ValueError(
                "unsupported PCAP format; expected classic PCAP (PCAP-NG is not supported)"
            )
        endian, fractional_scale = MAGIC[magic]
        major, minor, _zone, _sigfigs, snaplen, network = struct.unpack(
            endian + "HHiIII", global_header[4:24]
        )
        if major != 2 or minor not in {4, 3}:
            raise ValueError(f"unsupported PCAP version {major}.{minor}")
        if network != 1:
            raise ValueError(
                f"unsupported PCAP link type {network}; Ethernet (1) is required"
            )
        if snaplen <= 0 or snaplen > MAX_CAPTURED_FRAME_BYTES:
            raise ValueError(f"invalid PCAP snaplen: {snaplen}")

        while True:
            record_header = handle.read(16)
            if not record_header:
                break
            if len(record_header) != 16:
                raise ValueError("truncated PCAP record header")
            seconds, fraction, included_length, original_length = struct.unpack(
                endian + "IIII", record_header
            )
            stats.total_records += 1
            if fraction >= fractional_scale:
                raise ValueError("invalid PCAP timestamp fraction")
            if included_length > snaplen or included_length > MAX_CAPTURED_FRAME_BYTES:
                raise ValueError("PCAP record exceeds declared/allowed capture length")
            if original_length < included_length:
                raise ValueError("PCAP original length is smaller than included length")
            frame = _read_exact(handle, included_length, "packet data")

            parsed, reason = _parse_ethernet(frame, original_length)
            if parsed is None:
                _increment_skip(stats, reason)
                continue

            src_ip, dst_ip, src_port, dst_port, transport, packet_length = parsed
            timestamp = seconds + (fraction / fractional_scale)
            observations.append(
                PacketObservation(
                    timestamp=timestamp,
                    src_ip=src_ip,
                    src_port=src_port,
                    dst_ip=dst_ip,
                    dst_port=dst_port,
                    transport_protocol=transport,
                    packet_length_bytes=packet_length,
                )
            )
            stats.parsed_packets += 1

    return observations, stats
