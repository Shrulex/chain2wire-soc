"""CPU preparation for GraphSAGE host-interaction topology."""
from __future__ import annotations

from dataclasses import dataclass

from services.wire_ml.features import FlowWindow


HOST_FEATURES = (
    "out_bytes",
    "in_bytes",
    "out_flows",
    "in_flows",
    "unique_peers",
    "unique_ports",
    "mean_flow_duration",
    "mean_packets_per_second",
)


@dataclass(frozen=True, slots=True)
class HostInteractionGraph:
    host_ids: tuple[str, ...]
    node_features: tuple[tuple[float, ...], ...]
    edge_index: tuple[tuple[int, ...], tuple[int, ...]]
    flow_src_index: tuple[int, ...]
    flow_dst_index: tuple[int, ...]
    flow_ids: tuple[str, ...]


def build_host_interaction_graph(windows: list[FlowWindow]) -> HostInteractionGraph:
    """Build a directed host graph without inferring host role from IP address."""
    host_ids = sorted(
        {host for flow in windows for host in (flow.src_ip, flow.dst_ip)}
    )
    positions = {host: index for index, host in enumerate(host_ids)}
    stats = {
        host: {
            "out_bytes": 0.0,
            "in_bytes": 0.0,
            "out_flows": 0.0,
            "in_flows": 0.0,
            "peers": set(),
            "ports": set(),
            "duration": [],
            "pps": [],
        }
        for host in host_ids
    }

    src_indices: list[int] = []
    dst_indices: list[int] = []
    for flow in windows:
        src_index = positions[flow.src_ip]
        dst_index = positions[flow.dst_ip]
        src_indices.append(src_index)
        dst_indices.append(dst_index)

        source = stats[flow.src_ip]
        destination = stats[flow.dst_ip]
        source["out_bytes"] += flow.summary_features.get("source_bytes", 0.0)
        destination["in_bytes"] += flow.summary_features.get("destination_bytes", 0.0)
        source["out_flows"] += 1.0
        destination["in_flows"] += 1.0
        source["peers"].add(flow.dst_ip)
        destination["peers"].add(flow.src_ip)
        source["ports"].add(flow.dst_port)
        destination["ports"].add(flow.src_port)
        source["duration"].append(flow.summary_features.get("duration_seconds", 0.0))
        source["pps"].append(flow.summary_features.get("packets_per_second", 0.0))

    features: list[tuple[float, ...]] = []
    for host in host_ids:
        item = stats[host]
        duration = item["duration"]
        pps = item["pps"]
        features.append(
            (
                float(item["out_bytes"]),
                float(item["in_bytes"]),
                float(item["out_flows"]),
                float(item["in_flows"]),
                float(len(item["peers"])),
                float(len(item["ports"])),
                float(sum(duration) / len(duration) if duration else 0.0),
                float(sum(pps) / len(pps) if pps else 0.0),
            )
        )

    return HostInteractionGraph(
        host_ids=tuple(host_ids),
        node_features=tuple(features),
        edge_index=(tuple(src_indices), tuple(dst_indices)),
        flow_src_index=tuple(src_indices),
        flow_dst_index=tuple(dst_indices),
        flow_ids=tuple(flow.flow_id for flow in windows),
    )
