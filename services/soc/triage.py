"""Three-stage dialectical SOC workflow with optional LangGraph execution."""
from __future__ import annotations

from typing import Any, TypedDict

from shared.schemas import DialecticalDecision
from services.soc.policy import TriagePolicySnapshot, default_triage_policy
from services.soc.models import CorrelatedIncident, SocRecord
from services.soc.tools import challenger_tool, investigator_tool, judge_tool


class TriageState(TypedDict, total=False):
    incident: CorrelatedIncident
    records: list[SocRecord]
    investigator: dict[str, Any]
    challenger: dict[str, Any]
    judge: dict[str, Any]
    policy_snapshot: dict[str, Any]


def _investigator_node(state: TriageState) -> dict[str, Any]:
    return {"investigator": investigator_tool(state["incident"], state["records"])}


def _challenger_node(state: TriageState) -> dict[str, Any]:
    policy = TriagePolicySnapshot.model_validate(state["policy_snapshot"])
    return {
        "challenger": challenger_tool(
            state["investigator"],
            code_dismiss_score_max=policy.settings.code_dismiss_score_max,
            flow_dismiss_score_max=policy.settings.flow_dismiss_score_max,
        )
    }


def _judge_node(state: TriageState) -> dict[str, Any]:
    policy = TriagePolicySnapshot.model_validate(state["policy_snapshot"])
    return {
        "judge": judge_tool(
            state["incident"],
            state["investigator"],
            state["challenger"],
            code_dismiss_score_max=policy.settings.code_dismiss_score_max,
            flow_dismiss_score_max=policy.settings.flow_dismiss_score_max,
        )
    }


def build_langgraph():
    """Build an optional LangGraph backend without an external LLM."""
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError("LangGraph is optional; install the soc extra to enable it") from exc
    graph = StateGraph(TriageState)
    graph.add_node("investigator", _investigator_node)
    graph.add_node("challenger", _challenger_node)
    graph.add_node("judge", _judge_node)
    graph.add_edge(START, "investigator")
    graph.add_edge("investigator", "challenger")
    graph.add_edge("challenger", "judge")
    graph.add_edge("judge", END)
    return graph.compile()


def run_dialectical_triage(
    incident: CorrelatedIncident,
    records: list[SocRecord],
    *,
    use_langgraph: bool | None = None,
    policy_snapshot: dict[str, Any] | TriagePolicySnapshot | None = None,
) -> DialecticalDecision:
    active_policy = (
        policy_snapshot
        if isinstance(policy_snapshot, TriagePolicySnapshot)
        else TriagePolicySnapshot.model_validate(policy_snapshot)
        if policy_snapshot is not None
        else default_triage_policy()
    )
    state: TriageState = {
        "incident": incident,
        "records": records,
        "policy_snapshot": active_policy.model_dump(mode="json"),
    }
    if use_langgraph is not False:
        try:
            graph = build_langgraph()
        except RuntimeError:
            if use_langgraph is True:
                raise
        else:
            state = graph.invoke(state)
    if "investigator" not in state:
        state.update(_investigator_node(state))
    if "challenger" not in state:
        state.update(_challenger_node(state))
    if "judge" not in state:
        state.update(_judge_node(state))
    result = state["judge"]
    return DialecticalDecision(
        incident_id=incident.incident_id,
        scenario_id=incident.scenario_id,
        linked_alert_ids=result["linked_alert_ids"],
        investigator_hypothesis=state["investigator"]["hypothesis"],
        challenger_rebuttal=state["challenger"]["rebuttal"],
        sandbox_verdicts=result["sandbox_verdicts"],
        final_verdict=result["final_verdict"],
        confidence=result["confidence"],
        evidence_refs=result["evidence_refs"],
        sarif_artifact_ref=result["sarif_artifact_ref"],
        triage_policy_version=active_policy.version,
        triage_policy_sha256=active_policy.sha256,
    )
