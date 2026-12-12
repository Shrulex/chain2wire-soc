from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from services.ingestion.main import create_app
from services.ingestion.normalization import normalize_batch
from services.ingestion.sigma import SigmaRuleValidationError, compile_sigma_rule, evaluate_sigma_rule


RULE = """title: Account Tampering - Suspicious Failed Logon Reasons
id: 9eb99343-d336-4020-a3cd-67f3819e68ee
status: test
description: Detect uncommon failed Windows logon reasons.
tags:
  - attack.initial-access
  - attack.execution
  - attack.t1059.001
  - attack.t1059.001
  - attack.custom-framework-label
logsource:
  product: windows
  service: security
detection:
  selection_eid:
    EventID:
      - 4625
      - 4776
  selection_status:
    - Status:
        - "0xC0000072"
        - "0xC000006F"
        - "0xC0000070"
    - SubStatus:
        - "0xC0000072"
        - "0xC000006F"
        - "0xC0000070"
  filter:
    SubjectUserSid: "S-1-0-0"
  condition: all of selection_* and not filter
level: medium
"""


def _windows_event_xml(*, status: str, subject_sid: str = "S-1-5-18") -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event">
  <System>
    <Provider Name="Microsoft-Windows-Security-Auditing" />
    <EventID>4625</EventID>
    <Level>0</Level>
    <TimeCreated SystemTime="2026-12-11T08:00:00.000Z" />
    <EventRecordID>918273</EventRecordID>
    <Channel>Security</Channel>
    <Computer>DC-01.example.test</Computer>
  </System>
  <EventData>
    <Data Name="SubjectUserSid">{subject_sid}</Data>
    <Data Name="TargetUserName">analyst</Data>
    <Data Name="Status">{status}</Data>
    <Data Name="LogonType">3</Data>
    <Data Name="IpAddress">192.0.2.44</Data>
  </EventData>
</Event>"""


def test_sigma_subset_matches_windows_event_and_respects_filter():
    compiled = compile_sigma_rule(RULE)
    parsed = normalize_batch(
        _windows_event_xml(status="0xC0000072"),
        file_format="xml",
        source_name="security-export.xml",
    )
    assert len(parsed.events) == 1
    match = evaluate_sigma_rule(compiled, parsed.events[0])
    assert match is not None
    assert match["rule_id"] == "9eb99343-d336-4020-a3cd-67f3819e68ee"
    assert set(match["matched_selections"]) == {"selection_eid", "selection_status"}
    assert match["attack_tactics"] == ["attack.execution", "attack.initial-access"]
    assert match["attack_mapping_source"] == "sigma_rule_tags"
    assert match["attack_techniques"] == [{
        "tag": "attack.t1059.001",
        "technique_id": "T1059.001",
        "url": "https://attack.mitre.org/techniques/T1059/001/",
        "source": "sigma_rule_tag",
    }]
    assert "not inferred from this event" in match["attack_mapping_note"]

    filtered = normalize_batch(
        _windows_event_xml(status="0xC0000072", subject_sid="S-1-0-0"),
        file_format="xml",
        source_name="security-export.xml",
    )
    assert evaluate_sigma_rule(compiled, filtered.events[0]) is None


def test_sigma_subset_rejects_unknown_modifiers_products_and_condition_references():
    invalid_rules = [
        RULE.replace("EventID:", "EventID|re:"),
        RULE.replace("product: windows", "product: linux"),
        RULE.replace("all of selection_*", "all of missing_*"),
    ]
    for value in invalid_rules:
        with pytest.raises(SigmaRuleValidationError):
            compile_sigma_rule(value)


def test_sigma_safe_yaml_rejects_duplicate_keys_python_tags_and_recursive_aliases():
    duplicate = RULE.replace("status: test\n", "status: test\nstatus: stable\n")
    python_tag = "!!python/object/apply:os.system ['echo unsafe']"
    recursive = (
        "title: recursive\n"
        "id: 9eb99343-d336-4020-a3cd-67f3819e68ee\n"
        "detection: &loop\n  selection: *loop\n  condition: selection\n"
    )
    for value in (duplicate, python_tag, recursive):
        with pytest.raises(SigmaRuleValidationError):
            compile_sigma_rule(value)


def test_sigma_versions_rules_and_keeps_historical_matches(tmp_path):
    app = create_app(tmp_path / "sigma.sqlite3")
    with TestClient(app) as client:
        imported = client.post(
            "/api/v1/rules/import",
            content=RULE,
            headers={"content-type": "application/yaml"},
        )
        assert imported.status_code == 200, imported.text
        metadata = imported.json()["rule"]
        assert metadata["enabled"] is True
        assert metadata["version"] == 1

        upload_headers = {
            "content-type": "application/octet-stream",
            "x-source-format": "xml",
            "x-source-name": "security-export.xml",
        }
        xml = _windows_event_xml(status="0xC0000072")
        upload = client.post("/api/v1/ingest", content=xml, headers=upload_headers)
        assert upload.status_code == 202, upload.text
        assert upload.json()["rule_matches_created"] == 1
        assert upload.json()["delivery_status"] == "not_configured"
        assert upload.json()["pending_outbox"] >= 2

        pending = app.state.event_store.pending_events(limit=20)
        pending_topics = {item["topic"] for item in pending}
        assert {"security.telemetry", "security.sigma.matches"}.issubset(pending_topics)
        derived = [
            item for item in pending
            if item["topic"] == "security.sigma.matches"
        ]
        assert len(derived) == 1
        derived_payload = app.state.event_store.get_event(derived[0]["event_id"])
        assert derived_payload["event_type"] == "sigma_rule_match"
        assert "event:" + derived_payload["source_event_id"] in derived_payload["evidence_refs"]
        assert derived_payload["rule_id"] == metadata["rule_id"]
        assert derived_payload["rule_version"] == 1
        assert len(derived_payload["rule_sha256"]) == 64

        duplicate = client.post("/api/v1/ingest", content=xml, headers=upload_headers)
        assert duplicate.status_code == 202, duplicate.text
        assert duplicate.json()["duplicates"] == 1
        assert duplicate.json()["rule_matches_created"] == 0

        matches = client.get("/api/v1/rules/matches?limit=20")
        assert matches.status_code == 200
        assert matches.json()["count"] == 1
        assert matches.json()["matches"][0]["match"]["title"] == metadata["title"]
        stored_match = matches.json()["matches"][0]["match"]
        assert stored_match["attack_tactics"] == ["attack.initial-access", "attack.execution"] or stored_match["attack_tactics"] == ["attack.execution", "attack.initial-access"]
        assert stored_match["attack_techniques"][0]["technique_id"] == "T1059.001"

        updated_rule = RULE.replace(
            "Detect uncommon failed Windows logon reasons.",
            "Detect uncommon failed Windows logon reasons. Rule revision two.",
        )
        updated = client.post(
            "/api/v1/rules/import",
            content=updated_rule,
            headers={"content-type": "application/yaml"},
        )
        assert updated.status_code == 200
        assert updated.json()["rule"]["version"] == 2
        assert updated.json()["matches_created"] == 1
        assert client.get("/api/v1/rules/matches").json()["count"] == 2

        disabled = client.post(
            f"/api/v1/rules/{metadata['rule_id']}/enabled",
            json={"enabled": False},
        )
        assert disabled.status_code == 200
        assert disabled.json()["rule"]["enabled"] is False
        assert disabled.json()["sigma_match_relay_configured"] is False
        assert "soc_relay_delivery" not in disabled.json()
        assert client.get("/api/v1/rules/matches").json()["count"] == 2


def test_sigma_rule_import_is_size_bounded_and_remote_api_is_authenticated(tmp_path):
    app = create_app(tmp_path / "sigma-auth.sqlite3", api_token="sigma-secret")
    with TestClient(app) as client:
        denied = client.get("/api/v1/rules")
        assert denied.status_code == 401
        too_large = client.post(
            "/api/v1/rules/import",
            content=" " * (16 * 1024 + 1),
            headers={"Authorization": "Bearer sigma-secret"},
        )
        assert too_large.status_code == 413
        allowed = client.get(
            "/api/v1/rules",
            headers={"Authorization": "Bearer sigma-secret"},
        )
        assert allowed.status_code == 200


def test_attack_mapping_ignores_unknown_attack_labels_and_deduplicates_rule_tags():
    from services.ingestion.sigma import _attack_tag_context

    context = _attack_tag_context((
        "attack.execution",
        "attack.execution",
        "attack.t1059.001",
        "attack.t1059.001",
        "attack.custom-framework-label",
        "car.2016-04-005",
    ))
    assert context["attack_tactics"] == ["attack.execution"]
    assert [item["technique_id"] for item in context["attack_techniques"]] == ["T1059.001"]
    assert context["attack_mapping_source"] == "sigma_rule_tags"


class RecordingPublisher:
    def __init__(self):
        self.messages = []

    def publish(self, topic, key, payload_json):
        self.messages.append((topic, key, payload_json))


def test_sigma_match_is_published_to_its_own_topic_after_source_event(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "sigma-publish.sqlite3", publisher=publisher)
    with TestClient(app) as client:
        imported = client.post(
            "/api/v1/rules/import",
            content=RULE,
            headers={"content-type": "application/yaml"},
        )
        assert imported.status_code == 200, imported.text

        uploaded = client.post(
            "/api/v1/ingest",
            content=_windows_event_xml(status="0xC0000072"),
            headers={
                "content-type": "application/octet-stream",
                "x-source-format": "xml",
                "x-source-name": "security-publish.xml",
            },
        )
        assert uploaded.status_code == 202, uploaded.text
        assert uploaded.json()["rule_matches_created"] == 1
        assert uploaded.json()["pending_outbox"] == 0

    topics = [topic for topic, _, _ in publisher.messages]
    assert set(topics) == {"security.telemetry", "security.sigma.matches"}
    assert len(topics) == 2
    payloads_by_topic = {
        topic: json.loads(payload_json)
        for topic, _, payload_json in publisher.messages
    }
    source_payload = payloads_by_topic["security.telemetry"]
    derived_payload = payloads_by_topic["security.sigma.matches"]
    assert derived_payload["event_type"] == "sigma_rule_match"
    assert derived_payload["source_event_id"] == source_payload["event_id"]
    assert derived_payload["rule_id"] == imported.json()["rule"]["rule_id"]
    assert derived_payload["rule_sha256"] == imported.json()["rule"]["sha256"]


def test_single_event_ingestion_publishes_sigma_outbox_and_reports_final_delivery(tmp_path):
    publisher = RecordingPublisher()
    app = create_app(tmp_path / "sigma-single-event.sqlite3", publisher=publisher)
    event = normalize_batch(
        _windows_event_xml(status="0xC0000072"),
        file_format="xml",
        source_name="security-single-event.xml",
        scenario_id="sigma-single-event-scenario",
    ).events[0]

    with TestClient(app) as client:
        imported = client.post(
            "/api/v1/rules/import",
            content=RULE,
            headers={"content-type": "application/yaml"},
        )
        assert imported.status_code == 200, imported.text
        response = client.post("/api/v1/events", json=event.model_dump(mode="json"))

    assert response.status_code == 202, response.text
    assert response.json()["rule_matches_created"] == 1
    assert response.json()["delivery_status"] == "published"
    assert response.json()["outbox_pending"] == 0
    assert [item[0] for item in publisher.messages] == [
        "security.telemetry",
        "security.sigma.matches",
    ]


class FailingPublisher:
    def __init__(self):
        self.attempts = []

    def publish(self, topic, key, payload_json):
        self.attempts.append((topic, key, payload_json))
        if topic == "security.sigma.matches":
            raise OSError("temporary broker failure")


def test_sigma_derived_publish_failure_remains_in_durable_outbox(tmp_path):
    publisher = FailingPublisher()
    app = create_app(tmp_path / "sigma-publish-failure.sqlite3", publisher=publisher)
    event = normalize_batch(
        _windows_event_xml(status="0xC0000072"),
        file_format="xml",
        source_name="security-failure.xml",
        scenario_id="sigma-publish-failure",
    ).events[0]

    with TestClient(app) as client:
        client.post(
            "/api/v1/rules/import",
            content=RULE,
            headers={"content-type": "application/yaml"},
        )
        response = client.post("/api/v1/events", json=event.model_dump(mode="json"))

    assert response.status_code == 202
    assert response.json()["rule_matches_created"] == 1
    assert response.json()["delivery_status"] == "pending"
    assert response.json()["outbox_pending"] == 1
    assert [item[0] for item in publisher.attempts] == [
        "security.telemetry",
        "security.sigma.matches",
    ]


def test_external_raw_event_api_rejects_sigma_derived_event(tmp_path):
    app = create_app(tmp_path / "sigma-derived-only.sqlite3")
    derived = {
        "event_id": "forged-sigma-event",
        "event_type": "sigma_rule_match",
        "source_event_id": "some-source-event",
        "scenario_id": "forged-scenario",
        "rule_id": "rule-1",
        "rule_version": 1,
        "rule_title": "Forged rule result",
        "rule_level": "critical",
        "rule_status": "stable",
        "rule_sha256": "f" * 64,
        "matched_selections": ["selection"],
        "source_name": "unknown.xml",
        "source_format": "xml",
        "source_category": "authentication",
    }
    with TestClient(app) as client:
        response = client.post("/api/v1/events", json=derived)

    assert response.status_code == 422
    assert app.state.event_store.pending_count() == 0
