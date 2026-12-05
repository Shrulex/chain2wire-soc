"""Validate Chain2Wire-Bench metadata fixtures against shared event contracts."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from shared.schemas import IngestionEvent


FIXTURE_PATH = Path(__file__).with_name("scenarios.json")
EVENT_ADAPTER = TypeAdapter(IngestionEvent)
REQUIRED_SCENARIOS = {
    "bench-benign-001",
    "bench-code-only-002",
    "bench-network-only-003",
    "bench-cross-layer-004",
    "bench-harness-error-005",
    "bench-timeout-006",
}


def load_and_validate(path: Path = FIXTURE_PATH) -> dict[str, Any]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("benchmark_version") != "0.1.0":
        raise ValueError("unsupported benchmark_version")

    seen_event_ids: set[str] = set()
    scenario_ids: set[str] = set()
    for scenario in document.get("scenarios", []):
        scenario_id = scenario["scenario_id"]
        scenario_ids.add(scenario_id)
        parsed_events = []
        for raw_event in scenario.get("events", []):
            event = EVENT_ADAPTER.validate_python(raw_event)
            if event.scenario_id != scenario_id:
                raise ValueError(f"event {event.event_id} is assigned to the wrong scenario")
            if event.event_id in seen_event_ids:
                raise ValueError(f"duplicate event_id: {event.event_id}")
            seen_event_ids.add(event.event_id)
            parsed_events.append(event)

        if scenario_id == "bench-cross-layer-004":
            pr_events = [e for e in parsed_events if e.event_type == "pull_request"]
            builds = [e for e in parsed_events if e.event_type == "build_scenario"]
            flows = [e for e in parsed_events if e.event_type == "zeek_connection"]
            if not (len(pr_events) == len(builds) == len(flows) == 1):
                raise ValueError("cross-layer fixture must contain one PR, build, and flow")
            pr, build, flow = pr_events[0], builds[0], flows[0]
            if not (
                pr.pr_id == build.pr_id == flow.pr_id
                and pr.head_sha == build.commit_sha == flow.commit_sha
                and build.build_id == flow.build_id
                and build.container_id == flow.container_id
            ):
                raise ValueError("cross-layer fixture provenance identifiers do not match")

    missing = REQUIRED_SCENARIOS - scenario_ids
    if missing:
        raise ValueError(f"missing required scenarios: {sorted(missing)}")
    return document


def main() -> None:
    document = load_and_validate()
    event_count = sum(len(item["events"]) for item in document["scenarios"])
    print(
        f"Validated {len(document['scenarios'])} scenarios and {event_count} events "
        f"(benchmark v{document['benchmark_version']})."
    )


if __name__ == "__main__":
    main()
