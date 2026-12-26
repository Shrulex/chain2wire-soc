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



def test_load_summary_uses_successfully_accepted_writes_not_retry_attempts():
    from eval.verify_k6_summary import build_report, validate_report

    summary = {
        "state": {"testRunDurationMs": 600_000},
        "metrics": {
            "live_ingest_posts": {"values": {"count": 9_600}},
            "live_ingest_attempts": {"values": {"count": 9_601}},
            "live_ingest_retries": {"values": {"count": 1}},
            "live_overview_reads": {"values": {"count": 1_920}},
            "http_reqs": {"values": {"count": 11_521, "rate": 19.2}},
            "dropped_iterations": {"values": {"count": 0}},
            "http_req_failed": {"values": {"rate": 1 / 11_521}},
            "checks": {"values": {"rate": 1.0}},
            "http_req_duration": {"values": {"avg": 10.0, "p(95)": 15.0, "p(99)": 25.0, "max": 100.0}},
        },
    }
    report, duration = build_report(summary)
    validate_report(report, duration)
    assert report["workload"]["writes"] == 9_600
    assert report["workload"]["write_attempts"] == 9_601
    assert report["workload"]["transient_retries"] == 1


def test_load_summary_rejects_fewer_accepted_writes_even_when_attempts_are_high():
    from eval.verify_k6_summary import build_report, validate_report

    summary = {
        "state": {"testRunDurationMs": 600_000},
        "metrics": {
            "live_ingest_posts": {"values": {"count": 9_499}},
            "live_ingest_attempts": {"values": {"count": 9_600}},
            "live_ingest_retries": {"values": {"count": 101}},
            "live_overview_reads": {"values": {"count": 1_920}},
            "http_reqs": {"values": {"count": 11_520, "rate": 19.2}},
            "dropped_iterations": {"values": {"count": 0}},
            "http_req_failed": {"values": {"rate": 0.0}},
            "checks": {"values": {"rate": 1.0}},
            "http_req_duration": {"values": {"avg": 10.0, "p(95)": 15.0, "p(99)": 25.0, "max": 100.0}},
        },
    }
    report, duration = build_report(summary)
    try:
        validate_report(report, duration)
    except SystemExit as exc:
        assert "accepted_writes=9499" in str(exc)
    else:
        raise AssertionError("load contract must count accepted writes, not attempts")
