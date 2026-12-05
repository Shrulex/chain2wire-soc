"""Generate a tiny benign DNS PCAP for offline Zeek smoke tests.

Requires the optional `lab` dependencies: pip install -e ".[lab]".
The generated traffic is synthetic, local-documentation-address traffic only.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from scapy.all import DNS, DNSQR, DNSRR, Ether, IP, UDP, wrpcap


def generate(output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    query = (
        Ether(src="02:00:00:00:00:10", dst="02:00:00:00:00:53")
        / IP(src="192.0.2.10", dst="198.51.100.53")
        / UDP(sport=53000, dport=53)
        / DNS(
            id=0xC2A1,
            rd=1,
            qd=DNSQR(qname="example.test", qtype="A"),
        )
    )
    answer = (
        Ether(src="02:00:00:00:00:53", dst="02:00:00:00:00:10")
        / IP(src="198.51.100.53", dst="192.0.2.10")
        / UDP(sport=53, dport=53000)
        / DNS(
            id=0xC2A1,
            qr=1,
            aa=1,
            qd=DNSQR(qname="example.test", qtype="A"),
            an=DNSRR(rrname="example.test", type="A", rdata="203.0.113.7"),
        )
    )
    wrpcap(str(output), [query, answer])
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("lab/pcaps/m1-benign-dns.pcap"),
    )
    args = parser.parse_args()
    path = generate(args.out)
    print(f"Wrote synthetic benign DNS PCAP: {path}")


if __name__ == "__main__":
    main()
