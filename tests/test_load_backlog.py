from eval.verify_load_backlog import drain_complete


def test_load_backlog_requires_both_event_persistence_and_worker_processing():
    before = {
        "telemetry_events": 100,
        "worker": {"processed_count": 90},
    }
    after = {
        "telemetry_events": 1100,
        "worker": {"processed_count": 1090},
    }
    assert drain_complete(before, after, 1000)


def test_load_backlog_does_not_pass_on_api_acceptance_without_worker_drain():
    before = {
        "telemetry_events": 100,
        "worker": {"processed_count": 90},
    }
    after = {
        "telemetry_events": 1100,
        "worker": {"processed_count": 500},
    }
    assert not drain_complete(before, after, 1000)


def test_load_backlog_does_not_pass_on_worker_count_without_persisted_events():
    before = {
        "telemetry_events": 100,
        "worker": {"processed_count": 90},
    }
    after = {
        "telemetry_events": 500,
        "worker": {"processed_count": 1090},
    }
    assert not drain_complete(before, after, 1000)
