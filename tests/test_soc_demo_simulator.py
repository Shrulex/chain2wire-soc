from __future__ import annotations

from services.soc.demo_simulator import SCENARIOS, build_demo_scenario, list_demo_scenarios
from services.soc.models import get_record_id, parse_soc_record


def test_interactive_demo_exposes_four_named_inert_scenarios():
    assert set(SCENARIOS) == {
        "unsigned-container-deployment",
        "cicd-commit-runtime-mismatch",
        "zeek-dns-tunneling-exfiltration",
        "obfuscated-payload",
    }
    listed = list_demo_scenarios()
    assert len(listed) == 4
    assert all(item["execution"] == "synthetic inert events; no payload execution" for item in listed)


def test_every_demo_scenario_is_composed_of_typed_records_and_unique_ids():
    for key in SCENARIOS:
        scenario = build_demo_scenario(key, "123e4567-e89b-12d3-a456-426614174000")
        assert scenario["scenario"] == key
        assert scenario["attack_tags"]
        record_ids = []
        record_types = []
        for item in scenario["records"]:
            record = parse_soc_record(item["record_type"], item["payload"])
            record_ids.append(get_record_id(record))
            record_types.append(item["record_type"])
        assert len(record_ids) == len(set(record_ids))
        assert "code_alert" in record_types
        assert "flow_alert" in record_types
        assert "security_telemetry" in record_types


def test_obfuscated_payload_example_is_never_executed():
    scenario = build_demo_scenario(
        "obfuscated-payload",
        "123e4567-e89b-12d3-a456-426614174000",
    )
    code = next(item["payload"] for item in scenario["records"] if item["record_type"] == "code_alert")
    telemetry = next(item["payload"] for item in scenario["records"] if item["record_type"] == "security_telemetry")

    assert "eval(" in code["sliced_code"]
    assert telemetry["attributes"]["execution_performed"] is False
    assert "DRY_RUN" not in code["sliced_code"]
