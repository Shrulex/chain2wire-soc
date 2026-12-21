export type Provenance = {
  pr_id?: string | null;
  commit_sha?: string | null;
  build_id?: string | null;
  container_id?: string | null;
};

export type EvidenceRecord = {
  record_id: string;
  record_type: string;
  scenario_id: string;
  timestamp: string;
  evidence_refs: string[];
  provenance: Provenance;
  alert_id?: string | null;
  details: Record<string, unknown>;
};

export type CorrelationEdge = {
  edge_id: string;
  scenario_id: string;
  source_record_id: string;
  target_record_id: string;
  source_record_type: string;
  target_record_type: string;
  relation: string;
  relation_type?: "source_lineage" | "execution_lineage" | "evidence_reference" | "verifier_binding" | null;
  matched_keys: string[];
  evidence_refs: string[];
};

export type ContextualAssociation = {
  association_id: string;
  source_record_id: string;
  source_record_type: "security_telemetry";
  target_record_type: "zeek_connection";
  status: "matched" | "ambiguous";
  relation: "endpoint_tuple_within_time_window_non_causal";
  target_record_id?: string | null;
  candidate_record_ids: string[];
  matched_fields: string[];
  time_delta_seconds?: number | null;
  window_seconds: number;
};

export type Incident = {
  incident_id: string;
  scenario_id: string;
  record_ids: string[];
  linked_alert_ids: string[];
  code_alert_ids: string[];
  flow_alert_ids: string[];
  sandbox_verdict_ids: string[];
  drift_observation_ids?: string[];
  edges: CorrelationEdge[];
  contextual_associations?: ContextualAssociation[];
  evidence_refs: string[];
  decision?: Decision | null;
};

export type Decision = {
  incident_id: string;
  scenario_id: string;
  linked_alert_ids: string[];
  investigator_hypothesis: string;
  challenger_rebuttal: string;
  sandbox_verdicts: unknown[];
  final_verdict: "ESCALATE_BLOCK" | "DISMISS_FP" | "NEEDS_HUMAN";
  confidence: number;
  evidence_refs: string[];
  sarif_artifact_ref?: string | null;
  created_at: string;
};

export type IncidentDetail = {
  incident: Incident;
  decision: Decision | null;
  records: EvidenceRecord[];
};

export type ApiError = {
  detail?: string;
};
