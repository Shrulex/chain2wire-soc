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
