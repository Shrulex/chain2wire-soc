from eval.verify_k6_summary import _tagged_status_counts


def test_tagged_status_counter_aggregates_http_status_codes():
    metrics = {
        "live_ingest_status{status:202}": {"values": {"count": 9000}},
        "live_ingest_status{status:207}": {"values": {"count": 600}},
        "live_ingest_status{status:429}": {"values": {"count": 3}},
        "live_overview_status{status:200}": {"values": {"count": 1900}},
    }
    assert _tagged_status_counts(metrics, "live_ingest_status") == {
        "202": 9000,
        "207": 600,
        "429": 3,
    }
    assert _tagged_status_counts(metrics, "live_overview_status") == {"200": 1900}
