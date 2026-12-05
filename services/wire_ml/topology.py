"""CPU preparation for context-aware GraphSAGE host-interaction topology.

Graph edges and host aggregates are built from unique flow IDs. Overlapping
windows of the same flow remain separate temporal examples but do not inflate
the session topology's flow/byte counts.
"""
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
    """Build a directed context graph and one endpoint pair per scored window.

    Unique-flow aggregation prevents overlapping windows from counting the same
    connection repeatedly. edge_index has one edge per unique flow, while the
    flow endpoint arrays retain one mapping for every temporal window.
    """
    if not windows:
        raise ValueError("at least one flow window is required")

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

    flow_src_indices: list[int] = []
    flow_dst_indices: list[int] = []
    unique_edges: dict[str, tuple[int, int]] = {}
    unique_flows: dict[str, FlowWindow] = {}

    for flow in windows:
        src_index = positions[flow.src_ip]
        dst_index = positions[flow.dst_ip]
        flow_src_indices.append(src_index)
        flow_dst_indices.append(dst_index)
        edge = (src_index, dst_index)
        existing = unique_edges.get(flow.flow_id)
        if existing is not None and existing != edge:
            raise ValueError(
                f"flow_id {flow.flow_id!r} is associated with multiple endpoint pairs"
            )
        unique_edges.setdefault(flow.flow_id, edge)
        unique_flows.setdefault(flow.flow_id, flow)

    for flow in unique_flows.values():
        source = stats[flow.src_ip]
        destination = stats[flow.dst_ip]
        source["out_bytes"] += float(flow.summary_features.get("source_bytes", 0.0))
        destination["in_bytes"] += float(flow.summary_features.get("destination_bytes", 0.0))
        source["out_flows"] += 1.0
        destination["in_flows"] += 1.0
        source["peers"].add(flow.dst_ip)
        destination["peers"].add(flow.src_ip)
        source["ports"].add(flow.dst_port)
        destination["ports"].add(flow.src_port)
        source["duration"].append(float(flow.summary_features.get("duration_seconds", 0.0)))
        source["pps"].append(float(flow.summary_features.get("packets_per_second", 0.0)))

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
        edge_index=(
            tuple(edge[0] for edge in unique_edges.values()),
            tuple(edge[1] for edge in unique_edges.values()),
        ),
        flow_src_index=tuple(flow_src_indices),
        flow_dst_index=tuple(flow_dst_indices),
        flow_ids=tuple(flow.flow_id for flow in windows),
    )
