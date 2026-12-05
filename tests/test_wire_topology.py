from services.wire_ml.features import extract_flow_windows
from services.wire_ml.pcap import PacketObservation
from services.wire_ml.topology import HOST_FEATURES, build_host_interaction_graph


def test_host_interaction_graph_preserves_flow_direction():
    packets = [
        PacketObservation(1.0, "192.0.2.1", 50000, "198.51.100.2", 443, "tcp", 100),
        PacketObservation(1.1, "198.51.100.2", 443, "192.0.2.1", 50000, "tcp", 200),
    ]
    windows = extract_flow_windows(packets, "capture", "scenario")
    graph = build_host_interaction_graph(windows)

    assert len(graph.host_ids) == 2
    assert len(graph.node_features[0]) == len(HOST_FEATURES)
    assert graph.edge_index[0] == graph.flow_src_index
    assert graph.edge_index[1] == graph.flow_dst_index
    assert graph.flow_ids == (windows[0].flow_id,)


def test_host_graph_uses_multi_flow_context_without_double_counting_windows():
    packets = [
        # A -> B
        PacketObservation(1.0, "192.0.2.1", 50000, "198.51.100.2", 443, "tcp", 100),
        PacketObservation(1.1, "198.51.100.2", 443, "192.0.2.1", 50000, "tcp", 200),
        # A -> C
        PacketObservation(2.0, "192.0.2.1", 50001, "203.0.113.3", 443, "tcp", 120),
        PacketObservation(2.1, "203.0.113.3", 443, "192.0.2.1", 50001, "tcp", 220),
        # B -> C
        PacketObservation(3.0, "198.51.100.2", 50002, "203.0.113.3", 443, "tcp", 140),
        PacketObservation(3.1, "203.0.113.3", 443, "198.51.100.2", 50002, "tcp", 240),
    ]
    windows = extract_flow_windows(packets, "capture", "scenario")
    assert len(windows) == 3

    # The first flow appears twice to model overlapping temporal windows.
    graph = build_host_interaction_graph(
        [windows[0], windows[0], windows[1], windows[2]]
    )

    assert len(graph.host_ids) == 3
    assert len(graph.flow_src_index) == 4
    assert len(graph.flow_dst_index) == 4
    assert len(graph.edge_index[0]) == 3
    assert graph.flow_src_index[0] == graph.flow_src_index[1]

    host_a = graph.host_ids.index("192.0.2.1")
    assert graph.node_features[host_a][2] == 2.0  # two unique outbound flows
