from services.wire_ml.features import (
    FlowAnnotation,
    canonical_flow_key,
    extract_flow_windows,
)
from services.wire_ml.pcap import PacketObservation
from shared.schemas import ApplicationProtocol, TransportProtocol


def sample_packets():
    return [
        PacketObservation(10.0, "192.0.2.10", 53000, "198.51.100.8", 443, "udp", 100),
        PacketObservation(10.1, "198.51.100.8", 443, "192.0.2.10", 53000, "udp", 200),
        PacketObservation(10.2, "192.0.2.10", 53000, "198.51.100.8", 443, "udp", 120),
    ]


def test_udp_443_is_not_automatically_labeled_quic_or_doh():
    windows = extract_flow_windows(sample_packets(), "capture-a", "scenario-a")

    assert len(windows) == 1
    assert windows[0].transport_protocol == "udp"
    assert windows[0].application_protocol == "unknown"
    assert windows[0].source_label is None


def test_protocol_labels_require_explicit_flow_annotation():
    packets = sample_packets()
    key = canonical_flow_key(packets[0])
    annotation = FlowAnnotation(
        transport_protocol=TransportProtocol.QUIC,
        application_protocol=ApplicationProtocol.HTTP3,
        source_label="source-dataset-original-label",
        dataset_id="fixture-dataset-v1",
        group_id="session-001",
        split="train",
        target_label=0,
    )

    windows = extract_flow_windows(
        packets, "capture-b", "scenario-b", annotations={key: annotation}
    )

    assert windows[0].transport_protocol == "quic"
    assert windows[0].application_protocol == "http3"
    assert windows[0].source_label == "source-dataset-original-label"
    assert windows[0].target_label == 0
    assert windows[0].group_id == "session-001"


def test_packet_windows_have_fixed_shape_mask_and_initiator_direction():
    windows = extract_flow_windows(
        sample_packets(), "capture-c", "scenario-c", window_size=4, stride=2
    )
    window = windows[0]

    assert len(window.packet_size_signed_log) == 4
    assert len(window.inter_arrival_log_ms) == 4
    assert len(window.direction) == 4
    assert len(window.mask) == 4
    assert window.mask == (1.0, 1.0, 1.0, 0.0)
    assert window.direction[:3] == (1.0, -1.0, 1.0)
    assert window.inter_arrival_log_ms[0] == 0.0
    assert window.summary_features["packet_count"] == 3.0


def test_repeated_capture_extraction_is_deterministic():
    first = extract_flow_windows(sample_packets(), "capture-d", "scenario-d")
    second = extract_flow_windows(sample_packets(), "capture-d", "scenario-d")

    assert first[0].flow_id == second[0].flow_id
    assert first[0].window_id == second[0].window_id
    assert first[0].to_json() == second[0].to_json()
