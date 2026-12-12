"""Bounded global evidence graph built from exact shared provenance references.

The graph is an inspection aid, not an anomaly detector. It links each typed
record to explicit PR, commit, build, container, or evidence-reference nodes.
Scenario IDs, timestamps, hostnames, and network proximity are never edges.
"""
from __future__ import annotations

import hashlib
from typing import Any, Iterable

from services.soc.models import SocRecord, get_record_id, get_record_type


PROVENANCE_ATTRIBUTES = ("pr_id", "commit_sha", "build_id", "container_id")
MAX_GRAPH_RECORDS = 2_000
MAX_GRAPH_EDGES = 12_000
MAX_REFERENCE_LENGTH = 512


def _reference_node_id(kind: str, value: str) -> str:
    digest = hashlib.sha256(
        (kind + "\0" + value).encode("utf-8", errors="strict")
    ).hexdigest()
    return "ref:" + digest[:32]


def _safe_reference(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    if not normalized or len(normalized) > MAX_REFERENCE_LENGTH:
        return None
    if any(ord(character) < 32 or ord(character) == 127 for character in normalized):
        return None
    return normalized


def _record_label(record: SocRecord) -> str:
    record_type = get_record_type(record)
    if record_type == "code_alert":
        return str(getattr(record, "file_path", "code alert"))[:160]
    if record_type == "code_static_candidate":
        rule = str(getattr(record, "rule_id", "static rule"))
        path = str(getattr(record, "file_path", "source file"))
        return ("static candidate · " + rule + " · " + path)[:160]
    if record_type == "flow_alert":
        return "encrypted flow alert"
    if record_type == "sandbox_verdict":
        return "sandbox " + str(getattr(record, "verdict", "verdict"))
    if record_type == "security_telemetry":
        category = str(getattr(record, "category", "telemetry"))
        source = str(getattr(record, "source_name", "source"))
        return (source + " · " + category)[:160]
    if record_type == "pull_request":
        return str(getattr(record, "repository", "repository")) + " · PR " + str(getattr(record, "pr_number", ""))
    if record_type == "build_scenario":
        return str(getattr(record, "repository", "build")) + " · " + str(getattr(record, "build_id", ""))
    if record_type == "zeek_connection":
        return "Zeek connection " + str(getattr(record, "zeek_uid", ""))
    return record_type


def build_evidence_graph(
    records: Iterable[SocRecord],
    *,
    truncated: bool = False,
) -> dict[str, Any]:
    """Create a deterministic bipartite record/reference graph from typed records."""
    selected = list(records)
    if len(selected) > MAX_GRAPH_RECORDS:
        raise ValueError(f"graph input exceeds {MAX_GRAPH_RECORDS} records")
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    reference_members: dict[str, set[str]] = {}

    sigma_source_ids = {
        value for item in selected
        if get_record_type(item) == "sigma_rule_match"
        for value in [_safe_reference(getattr(item, "source_event_id", None))]
        if value is not None
    }

    for record in selected:
        record_id = get_record_id(record)
        record_type = get_record_type(record)
        node_id = "record:" + record_id
        if node_id in nodes:
            # Record IDs are a primary key; duplicate identities must not silently
            # turn distinct payloads into one visual node.
            raise ValueError(f"duplicate record ID in graph input: {record_id}")
        nodes[node_id] = {
            "id": node_id,
            "node_type": "record",
            "record_id": record_id,
            "record_type": record_type,
            "scenario_id": record.scenario_id,
            "timestamp": getattr(record, "timestamp", None).isoformat()
            if getattr(record, "timestamp", None) is not None else None,
            "label": _record_label(record),
        }

        references: list[tuple[str, str]] = []
        for attribute in PROVENANCE_ATTRIBUTES:
            value = _safe_reference(getattr(record, attribute, None))
            if value:
                references.append((attribute, value))
        for reference in getattr(record, "evidence_refs", []) or []:
            value = _safe_reference(reference)
            if value:
                references.append(("evidence_ref", value))

        # Sigma-derived records identify their parent telemetry by exact event
        # ID. Represent both sides with the same reference key so the global
        # bipartite graph can display the precise source-event relationship.
        if record_type == "sigma_rule_match":
            source_event_id = _safe_reference(getattr(record, "source_event_id", None))
            if source_event_id:
                references.append(("event_id", source_event_id))
        elif record_id in sigma_source_ids:
            references.append(("event_id", record_id))

        seen: set[tuple[str, str]] = set()
        for kind, value in references:
            if (kind, value) in seen:
                continue
            seen.add((kind, value))
            if len(edges) >= MAX_GRAPH_EDGES:
                raise ValueError(f"graph input creates more than {MAX_GRAPH_EDGES} reference edges")
            reference_id = _reference_node_id(kind, value)
            if reference_id not in nodes:
                nodes[reference_id] = {
                    "id": reference_id,
                    "node_type": "reference",
                    "reference_type": kind,
                    "value": value,
                    "label": kind + " · " + value[:96],
                }
            edge_digest = hashlib.sha256(
                (node_id + "\0" + reference_id + "\0" + kind).encode("utf-8")
            ).hexdigest()[:24]
            edges.append({
                "id": "link:" + edge_digest,
                "source": node_id,
                "target": reference_id,
                "relation": "explicit_reference",
                "reference_type": kind,
            })
            reference_members.setdefault(reference_id, set()).add(record_id)

    if len(edges) > MAX_GRAPH_EDGES:
        raise ValueError(f"graph input creates more than {MAX_GRAPH_EDGES} reference edges")

    shared_references = [
        {
            "reference_node_id": reference_id,
            "reference_type": nodes[reference_id]["reference_type"],
            "value": nodes[reference_id]["value"],
            "record_ids": sorted(record_ids),
            "record_count": len(record_ids),
        }
        for reference_id, record_ids in reference_members.items()
        if len(record_ids) > 1
    ]
    shared_references.sort(
        key=lambda item: (-item["record_count"], item["reference_type"], item["value"])
    )

    return {
        "nodes": sorted(nodes.values(), key=lambda item: item["id"]),
        "edges": sorted(edges, key=lambda item: item["id"]),
        "record_count": len(selected),
        "reference_node_count": sum(
            1 for item in nodes.values() if item["node_type"] == "reference"
        ),
        "edge_count": len(edges),
        "shared_reference_count": len(shared_references),
        "shared_references": shared_references,
        "truncated": bool(truncated),
        "graph_policy": {
            "edge_basis": "exact shared PR/commit/build/container identifiers, exact evidence references, or an exact Sigma source event ID",
            "scenario_id_is_not_a_link": True,
            "timestamp_proximity_is_not_a_link": True,
            "host_or_ip_coincidence_is_not_a_link": True,
            "anomaly_detection_performed": False,
        },
    }
