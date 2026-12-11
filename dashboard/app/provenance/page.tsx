"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { detailText, loadEvidenceSnapshot, type EvidenceSnapshot } from "@/lib/load-evidence";
import { shortId } from "@/lib/format";
import type { CorrelationEdge, EvidenceRecord, IncidentDetail } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";
type EdgeRow = { edge: CorrelationEdge; detail: IncidentDetail };
type SharedReference = {
  reference_node_id: string;
  reference_type: string;
  value: string;
  record_ids: string[];
  record_count: number;
};
type EvidenceGraphResponse = {
  record_count: number;
  reference_node_count: number;
  edge_count: number;
  shared_reference_count: number;
  shared_references: SharedReference[];
  truncated: boolean;
  graph_policy: {
    scenario_id_is_not_a_link: boolean;
    timestamp_proximity_is_not_a_link: boolean;
    host_or_ip_coincidence_is_not_a_link: boolean;
    anomaly_detection_performed: boolean;
  };
};

function recordLabel(record: EvidenceRecord | undefined): string {
  if (!record) return "Evidence record missing";
  const details = record.details;
  if (record.record_type === "code_alert") {
    return detailText(record, "file_path") + " · " + detailText(record, "sink_symbol");
  }
  if (record.record_type === "flow_alert") {
    return detailText(record, "destination_ip") + ":" + detailText(record, "destination_port");
  }
  if (record.record_type === "sandbox_verdict") {
    return detailText(record, "verdict") + " · " + detailText(record, "sandbox_type");
  }
  if (typeof details.repository === "string") return details.repository;
  return record.record_type;
}

export default function ProvenancePage() {
  const [snapshot, setSnapshot] = useState<EvidenceSnapshot | null>(null);
  const [graph, setGraph] = useState<EvidenceGraphResponse | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      loadEvidenceSnapshot(),
      fetch("/api/provenance/graph?limit=2000", { cache: "no-store" }).then(async (response) => {
        const payload: unknown = await response.json().catch(() => null);
        if (!response.ok) {
          const detail = payload && typeof payload === "object" && "detail" in payload
            && typeof payload.detail === "string" ? payload.detail : "Provenance graph request failed.";
          throw new Error(detail);
        }
        if (!payload || typeof payload !== "object" || !("shared_references" in payload)) {
          throw new Error("SOC API returned an invalid provenance graph.");
        }
        return payload as EvidenceGraphResponse;
      })
    ])
      .then(([result, graphResult]) => {
        if (active) {
          setSnapshot(result);
          setGraph(graphResult);
          setState("ready");
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : "Unexpected SOC API error");
          setState("error");
        }
      });
    return () => { active = false; };
  }, []);

  const rows = useMemo<EdgeRow[]>(() => {
    if (!snapshot) return [];
    return snapshot.details.flatMap((detail) =>
      detail.incident.edges.map((edge) => ({ edge, detail }))
    );
  }, [snapshot]);

  const linkedIds = useMemo(() => {
    const ids = new Set<string>();
    rows.forEach(({ edge }) => {
      ids.add(edge.source_record_id);
      ids.add(edge.target_record_id);
    });
    return ids;
  }, [rows]);

  const nodeCount = snapshot?.records.length || 0;
  const unlinkedCount = Math.max(0, nodeCount - linkedIds.size);

  return (
    <main className="app-shell">
      <Sidebar active="provenance" state={state} />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> PROVENANCE GRAPH</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "EVIDENCE LOADED" : state === "error" ? "API UNAVAILABLE" : "LOADING EVIDENCE"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">CROSS-LAYER PROVENANCE</div><h1>Provenance graph</h1><p>Explicit identifier links across code, flow and deterministic verification records.</p></div>
            <div className="heading-meta">READ-ONLY · NO TIMESTAMP-ONLY EDGES</div>
          </div>
          {state === "loading" && <div className="panel empty-state"><span className="spinner" />Loading linked evidence…</div>}
          {state === "error" && <div className="panel empty-state error-state"><strong>Could not load provenance evidence</strong><span>{error}</span></div>}
          {state === "ready" && snapshot && <>
            {graph && <div className="metric-grid">
              <Metric label="STORED RECORDS" value={graph.record_count} hint={graph.truncated ? "Newest 2,000 records · snapshot truncated" : "All records in the bounded current snapshot"} />
              <Metric label="REFERENCE NODES" value={graph.reference_node_count} hint="PR, commit, build, container and evidence references" />
              <Metric label="REFERENCE LINKS" value={graph.edge_count} hint="Record-to-reference edges" />
              <Metric label="SHARED REFERENCES" value={graph.shared_reference_count} hint="Exact references used by 2+ records" />
            </div>}
            {graph && <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">GLOBAL EVIDENCE LINEAGE</div><h2>Shared provenance references <span className="count-chip">{graph.shared_reference_count}</span></h2></div>
                <span className="field-help">Across all stored record types</span>
              </div>
              {graph.shared_references.length === 0 ? (
                <div className="empty-state">
                  <strong>No exact shared provenance references found</strong>
                  <span>Records remain visible without inferred links. Scenario membership, matching timestamps, common hosts and IPs are intentionally excluded from the edge rules.</span>
                </div>
              ) : (
                <div className="incident-table-wrap">
                  <table className="incident-table">
                    <thead><tr><th>REFERENCE TYPE</th><th>EXACT REFERENCE VALUE</th><th>LINKED RECORDS</th><th>COUNT</th></tr></thead>
                    <tbody>{graph.shared_references.map((reference) => (
                      <tr key={reference.reference_node_id}>
                        <td><strong>{reference.reference_type}</strong></td>
                        <td><span className="incident-id">{reference.value}</span></td>
                        <td><div className="field-help">{reference.record_ids.map((id) => shortId(id, 24)).join(" · ")}</div></td>
                        <td><span className="count-chip">{reference.record_count}</span></td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
              <div className="panel-foot"><span>GRAPH NODES ARE TYPED REFERENCES, NOT ATTACK VERDICTS</span><span>{graph.truncated ? "LATEST 2,000 RECORD SNAPSHOT" : "CURRENT STORED RECORDS"}</span></div>
            </section>}
            <section className="panel incident-panel">
              <div className="panel-header"><div><div className="eyebrow">CORRELATION EDGES</div><h2>Evidence relationships <span className="count-chip">{rows.length}</span></h2></div></div>
              {rows.length === 0 ? <div className="empty-state"><strong>No explicit provenance edges</strong><span>Scenario membership and timestamp proximity are not treated as causal links.</span></div> : (
                <div className="incident-table-wrap">
                  <table className="incident-table">
                    <thead><tr><th>SCENARIO</th><th>SOURCE RECORD</th><th>RELATION / MATCH KEYS</th><th>TARGET RECORD</th><th>INCIDENT</th></tr></thead>
                    <tbody>{rows.map(({ edge, detail }) => {
                      const source = detail.records.find((record) => record.record_id === edge.source_record_id);
                      const target = detail.records.find((record) => record.record_id === edge.target_record_id);
                      return <tr key={edge.edge_id}>
                        <td><span className="incident-id">{edge.scenario_id}</span></td>
                        <td><strong>{edge.source_record_type}</strong><small className="table-sub">{recordLabel(source)}</small><small className="table-sub">{shortId(edge.source_record_id, 16)}</small></td>
                        <td><strong>{edge.relation_type ?? edge.relation}</strong><small className="table-sub">{edge.matched_keys.join(" · ") || "Explicit reference"}</small></td>
                        <td><strong>{edge.target_record_type}</strong><small className="table-sub">{recordLabel(target)}</small><small className="table-sub">{shortId(edge.target_record_id, 16)}</small></td>
                        <td><Link className="open-link" href={"/incidents/" + encodeURIComponent(detail.incident.incident_id)}>OPEN ↗</Link></td>
                      </tr>;
                    })}</tbody>
                  </table>
                </div>
              )}
              <div className="panel-foot"><span>EDGES ARE DERIVED FROM EXPLICIT IDENTIFIERS</span><span>NO SCENARIO-ONLY OR CLOCK-ONLY CAUSALITY</span></div>
            </section>
            <section className="panel mini-panel analysis-note">
              <div className="eyebrow">CORRELATION POLICY</div>
              <h3>Missing links remain visible as missing</h3>
              <p>Only explicit PR, commit, build, container identifiers and exact evidence references create graph links. Scenario ID, timestamp proximity, common host and IP coincidence are not used as causal edges. The graph is a deterministic lineage view—not graph anomaly detection; no trained GNN is run here.</p>
            </section>
          </>}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>READ-ONLY · EVIDENCE-LINKED VIEW</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value, hint }: { label: string; value: number; hint: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div><div className="metric-hint">{hint}</div></div>;
}
