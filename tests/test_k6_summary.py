from eval.verify_k6_summary import build_report, validate_report


def _summary(duration_ms=600_000):
    return {
        "state": {"testRunDurationMs": duration_ms},
        "metrics": {
            "http_req_duration": {"values": {"avg": 120.0, "p(95)": 500.0, "p(99)": 900.0, "max": 1200.0}},
            "http_req_failed": {"values": {"rate": 0.0}},
            "checks": {"values": {"rate": 1.0}},
            "live_ingest_posts": {"values": {"count": 9600}},
            "live_ingest_attempts": {"values": {"count": 9600}},
            "live_ingest_retries": {"values": {"count": 0}},
            "live_overview_reads": {"values": {"count": 1920}},
            "http_reqs": {"values": {"count": 11520, "rate": 19.2}},
            "dropped_iterations": {"values": {"count": 0}},
        },
    }


def test_k6_report_uses_actual_test_run_duration_and_passes_contract():
    report, duration_ms = build_report(_summary())
    assert duration_ms == 600_000
    assert report["workload"]["duration_seconds"] == 600.0
    assert report["workload"]["worker_restart_during_burst"] is True
    validate_report(report, duration_ms)


def test_k6_report_rejects_missing_duration():
    import pytest

    with pytest.raises(ValueError, match="state.testRunDurationMs"):
        build_report({"metrics": {}})


def test_k6_report_rejects_short_run():
    import pytest

    report, duration_ms = build_report(_summary(300_000))
    with pytest.raises(SystemExit, match="shorter than the 10-minute"):
        validate_report(report, duration_ms)
