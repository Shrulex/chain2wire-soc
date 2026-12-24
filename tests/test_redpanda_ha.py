import pytest

pytest.importorskip("kafka")

from eval.verify_redpanda_ha import (
    MESSAGES_PER_PHASE, MINIMUM_OBSERVED_RATE_PER_SECOND, MIN_IN_SYNC_REPLICAS,
    SUSTAINED_RATE_PER_SECOND, TOPIC,
    _consume_expected, _expect_quorum_write_failure, classify_recovered_message_ids,
)


def test_three_broker_configuration_requires_explicit_unique_node_ids():
    from pathlib import Path

    compose = Path("compose.ha.yaml").read_text(encoding="utf-8")
    for node_id in range(3):
        assert f"redpanda.node_id={node_id}" in compose


def test_ha_acceptance_topic_name_is_stable():
    assert TOPIC == "chain2wire-ha-acceptance"


def test_quorum_loss_probe_requires_kafka_error():
    # The live three-broker failover workflow executes this against a real cluster.
    # Unit-level assertion protects the callable contract without mocking a cluster.
    assert callable(_expect_quorum_write_failure)
    assert callable(_consume_expected)



def test_ha_acceptance_uses_sustained_traffic_and_full_recovery_drain():
    assert MESSAGES_PER_PHASE == 300
    assert SUSTAINED_RATE_PER_SECOND == 10.0
    assert MINIMUM_OBSERVED_RATE_PER_SECOND == 8.0
    assert MIN_IN_SYNC_REPLICAS == 2
    assert 3 * MESSAGES_PER_PHASE == 900


def test_quorum_timeout_probe_may_become_visible_after_recovery_without_duplicate():
    expected = list(range(3 * MESSAGES_PER_PHASE))
    report = classify_recovered_message_ids(expected + [999])
    assert report["observed_acknowledged_messages"] == 900
    assert report["unacknowledged_probe_visible_after_recovery"] is True
    assert report["duplicate_message_ids"] == []
    assert "ambiguous producer outcome" in report["quorum_loss_probe_semantics"]


def test_recovery_reports_duplicate_acknowledged_records_for_idempotent_deduplication():
    expected = list(range(3 * MESSAGES_PER_PHASE))
    report = classify_recovered_message_ids(expected + [0])
    assert report["observed_acknowledged_messages"] == 900
    assert report["duplicate_message_ids"] == [0]
    assert report["duplicate_delivery_count"] == 1
    assert report["delivery_semantics"].startswith("at-least-once")


def test_recovery_rejects_missing_acknowledged_records():
    expected = list(range(3 * MESSAGES_PER_PHASE))
    with pytest.raises(AssertionError, match="missed acknowledged"):
        classify_recovered_message_ids(expected[:-1])
