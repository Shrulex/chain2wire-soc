import struct
from pathlib import Path

import pytest

from services.wire_ml.pcap import read_classic_pcap


def ipv4_udp(src, dst, sport, dport, payload=b"xxxx", fragment=0):
    import ipaddress

    udp_length = 8 + len(payload)
    udp = struct.pack("!HHHH", sport, dport, udp_length, 0) + payload
    total_length = 20 + len(udp)
    ip = (
        struct.pack("!BBHHHBBH4s4s",
            0x45, 0, total_length, 1, fragment, 64, 17, 0,
            ipaddress.IPv4Address(src).packed,
            ipaddress.IPv4Address(dst).packed,
        )
    )
    ethernet = b"\x00" * 12 + struct.pack("!H", 0x0800)
    return ethernet + ip + udp


def write_pcap(path: Path, packets):
    global_header = (
        b"\xd4\xc3\xb2\xa1"
        + struct.pack("<HHiIII", 2, 4, 0, 0, 65535, 1)
    )
    with path.open("wb") as handle:
        handle.write(global_header)
        for seconds, microseconds, frame in packets:
            handle.write(struct.pack("<IIII", seconds, microseconds, len(frame), len(frame)))
            handle.write(frame)


def test_payload_free_pcap_parser_reads_bidirectional_udp_metadata(tmp_path):
    path = tmp_path / "flow.pcap"
    packets = [
        (100, 0, ipv4_udp("192.0.2.10", "198.51.100.8", 53000, 443)),
        (100, 25_000, ipv4_udp("198.51.100.8", "192.0.2.10", 443, 53000, b"reply")),
    ]
    write_pcap(path, packets)

    parsed, stats = read_classic_pcap(path)

    assert len(parsed) == 2
    assert parsed[0].src_ip == "192.0.2.10"
    assert parsed[0].dst_port == 443
    assert parsed[0].transport_protocol == "udp"
    assert parsed[0].packet_length_bytes == 32
    assert parsed[1].src_ip == "198.51.100.8"
    assert parsed[1].packet_length_bytes == 33
    assert stats.total_records == 2
    assert stats.parsed_packets == 2


def test_pcap_parser_skips_non_first_ipv4_fragments(tmp_path):
    path = tmp_path / "fragment.pcap"
    frame = ipv4_udp(
        "192.0.2.1", "198.51.100.1", 50000, 53, fragment=1
    )
    write_pcap(path, [(100, 0, frame)])

    parsed, stats = read_classic_pcap(path)

    assert parsed == []
    assert stats.skipped_fragments == 1


def test_pcap_parser_rejects_pcapng_and_truncated_capture(tmp_path):
    pcapng = tmp_path / "input.pcapng"
    pcapng.write_bytes(b"\x0a\x0d\x0d\x0a" + b"\x00" * 32)
    with pytest.raises(ValueError, match="classic PCAP"):
        read_classic_pcap(pcapng)

    broken = tmp_path / "broken.pcap"
    broken.write_bytes(b"\xd4\xc3\xb2\xa1" + b"\x00" * 5)
    with pytest.raises(ValueError, match="truncated PCAP global header"):
        read_classic_pcap(broken)
