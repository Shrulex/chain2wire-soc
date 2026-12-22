"use client";

import Link from "next/link";
import Sidebar from "@/components/Sidebar";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { dateTime, percentage, shortId, textValue, verdictClass } from "@/lib/format";
import type { EvidenceRecord, IncidentDetail } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";

export default function IncidentDetailPage() {
  const params = useParams<{ incidentId: string }>();
  const incidentId = params.incidentId;
  const [data, setData] = useState<IncidentDetail | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  async function loadDetail() {
    setState("loading");
    setError("");
    try {
      const response = await fetch(`/api/incidents/${encodeURIComponent(incidentId)}`, { cache: "no-store" });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not load incident");
      setData(payload as IncidentDetail);
      setState("ready");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected API error");
      setState("error");
    }
  }


  useEffect(() => { void loadDetail(); }, [incidentId]);

  if (state === "loading") return <main className="detail-loading"><span className="spinner" />Loading evidence record…</main>;
  if (state === "error" || !data) return <main className="detail-loading"><strong>Incident unavailable</strong><span>{error}</span><Link href="/" className="secondary-button">Back to overview</Link></main>;

  const incident = data.incident;
  const decision = data.decision;
  const sortedRecords = [...data.records].sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp));
  const codeCount = data.records.filter((r) => r.record_type === "code_alert").length;
  const flowCount = data.records.filter((r) => r.record_type === "flow_alert").length;
  const sandboxCount = data.records.filter((r) => r.record_type === "sandbox_verdict").length;

  return (
    <main className="app-shell">
      <Sidebar active="detail" />

      <section className="main-panel">
        <header className="topbar"><div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> INCIDENT DETAIL</div><div className="topbar-right"><span className="live-indicator" /> EVIDENCE VIEW</div></header>
        <div className="page-content">
          <div className="back-row"><Link href="/">← BACK TO INCIDENTS</Link><span>{incident.scenario_id}</span></div>
          <div className="detail-heading">
            <div><div className="eyebrow">CORRELATED INCIDENT</div><h1>{shortId(incident.incident_id, 30)}</h1><p>Scenario {incident.scenario_id} · {data.records.length} evidence records</p></div>
            <div className="detail-actions">
              {decision && <span className={`status-pill large-pill ${verdictClass(decision.final_verdict)}`}>{decision.final_verdict.replaceAll("_", " ")}</span>}
              <span className="secondary-button" aria-label="Hosted dashboard is read only">READ-ONLY DEMO</span>
              <a className="secondary-button" href={`/api/incidents/${encodeURIComponent(incidentId)}/sarif`} target="_blank" rel="noreferrer">EXPORT SARIF ↗</a>
            </div>
          </div>

          <div className="detail-metric-grid">
            <DetailMetric label="CODE ALERTS" value={codeCount.toString().padStart(2, "0")} hint="Static / graph evidence" />
            <DetailMetric label="FLOW ALERTS" value={flowCount.toString().padStart(2, "0")} hint="Encrypted-flow evidence" />
            <DetailMetric label="SANDBOX VERDICTS" value={sandboxCount.toString().padStart(2, "0")} hint="Deterministic results" />
            <DetailMetric label="PROVENANCE EDGES" value={incident.edges.length.toString().padStart(2, "0")} hint="Explicit identifier links" />
          </div>

          <div className="detail-grid">
            <div className="detail-main-column">
              <section className="panel">
                <div className="panel-header"><div><div className="eyebrow">EVENT SEQUENCE</div><h2>Evidence timeline</h2></div><span className="count-chip">{sortedRecords.length} RECORDS</span></div>
                {sortedRecords.length === 0 ? <div className="empty-state">No evidence records are attached.</div> : <div className="timeline">{sortedRecords.map((record) => <EvidenceCard key={record.record_id} record={record} />)}</div>}
              </section>
              <section className="panel">
                <div className="panel-header"><div><div className="eyebrow">PROVENANCE GRAPH</div><h2>Explicit correlation links</h2></div><span className="count-chip">{incident.edges.length} EDGES</span></div>
                {incident.edges.length === 0 ? <div className="empty-state compact-empty">No explicit provenance links. Scenario membership alone is not causal evidence.</div> : <div className="edge-list">{incident.edges.map((edge) => <div className="edge-row" key={edge.edge_id}><div className="edge-nodes"><span>{edge.source_record_type}</span><b>→</b><span>{edge.target_record_type}</span></div><div className="edge-meta">{edge.matched_keys.map((key) => <span className="key-chip" key={key}>{key}</span>)}</div><small>{shortId(edge.source_record_id)} ↔ {shortId(edge.target_record_id)}</small></div>)}</div>}
              </section>
              <section className="panel">
                <div className="panel-header"><div><div className="eyebrow">NETWORK CONTEXT</div><h2>Endpoint / time associations</h2></div><span className="count-chip">{incident.contextual_associations?.length || 0} CONTEXT LINKS</span></div>
                <p className="muted-text">These are analyst-review associations based on matching endpoint tuples and source timestamps. They are not causal provenance edges and do not independently affect the final disposition.</p>
                {!incident.contextual_associations?.length ? <div className="empty-state compact-empty">No endpoint/time associations were found.</div> : <div className="edge-list">{incident.contextual_associations.map((association) => <div className="edge-row" key={association.association_id}><div className="edge-nodes"><span>security telemetry</span><b>↔</b><span>Zeek connection</span></div><div className="edge-meta"><span className="key-chip">{association.status.toUpperCase()}</span><span className="key-chip">NON-CAUSAL</span></div><small>Source {shortId(association.source_record_id)} · {association.target_record_id ? "Target " + shortId(association.target_record_id) : "Candidates " + association.candidate_record_ids.map((id) => shortId(id)).join(", ")} · {association.time_delta_seconds === null || association.time_delta_seconds === undefined ? "ambiguous time match" : association.time_delta_seconds.toFixed(3) + "s apart"}</small><small>Window ±{association.window_seconds}s · {association.matched_fields.join(", ")}</small></div>)}</div>}
              </section>
            </div>

            <aside className="detail-side-column">
              <section className="panel decision-panel">
                <div className="eyebrow">DIALECTICAL SOC</div><h2>Final disposition</h2>
                {decision ? <>
                  <div className={`decision-state ${verdictClass(decision.final_verdict)}`}>{decision.final_verdict.replaceAll("_", " ")}</div>
                  <div className="confidence-line"><span>Policy weight</span><strong>{percentage(decision.confidence)}</strong></div>
                  <div className="confidence-track"><i style={{ width: `${Math.max(0, Math.min(100, decision.confidence * 100))}%` }} /></div>
                  <p className="policy-note">This is a deterministic policy weight, not a calibrated probability.</p>
                  <div className="agent-block"><div className="agent-label"><span className="agent-marker investigator" /> INVESTIGATOR</div><p>{decision.investigator_hypothesis}</p></div>
                  <div className="agent-block"><div className="agent-label"><span className="agent-marker challenger" /> CHALLENGER</div><p>{decision.challenger_rebuttal}</p></div>
                  <div className="agent-block"><div className="agent-label"><span className="agent-marker judge" /> JUDGE</div><p>Disposition follows explicit provenance, linked verification and contradiction gates.</p></div>
                </> : <div className="empty-state compact-empty">This incident has not been triaged yet.</div>}
              </section>
              <section className="panel">
                <div className="eyebrow">TRACEABILITY</div><h3>Evidence references</h3>
                {incident.evidence_refs.length ? <div className="reference-list">{incident.evidence_refs.map((ref) => <div className="reference-item" key={ref}><span>⌁</span><code>{ref}</code></div>)}</div> : <p className="muted-text">No references recorded.</p>}
              </section>
              <section className="panel">
                <div className="eyebrow">PROVENANCE IDS</div><h3>Alert chain</h3>
                <div className="id-group"><small>CODE ALERTS</small>{incident.code_alert_ids.length ? incident.code_alert_ids.map((id) => <code key={id}>{id}</code>) : <span>—</span>}</div>
                <div className="id-group"><small>FLOW ALERTS</small>{incident.flow_alert_ids.length ? incident.flow_alert_ids.map((id) => <code key={id}>{id}</code>) : <span>—</span>}</div>
                <div className="id-group"><small>SANDBOX VERDICTS</small>{incident.sandbox_verdict_ids.length ? incident.sandbox_verdict_ids.map((id) => <code key={id}>{id}</code>) : <span>—</span>}</div>
              </section>
            </aside>
          </div>
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · EVIDENCE FIRST</span><span>LOCAL / LOOPBACK ONLY · REVIEW BEFORE RESPONSE</span></footer>
        </div>
      </section>
    </main>
  );
}

function DetailMetric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-hint">{hint}</div></div>;
}

function EvidenceCard({ record }: { record: EvidenceRecord }) {
  const details = record.details || {};
  const title = record.record_type.replaceAll("_", " ").toUpperCase();
  const score = typeof details.gnn_score === "number" ? details.gnn_score : typeof details.anomaly_score === "number" ? details.anomaly_score : null;
  const verdict = typeof details.verdict === "string" ? details.verdict : null;
  return (
    <article className="timeline-item">
      <div className="timeline-marker" />
      <div className="timeline-card">
        <div className="timeline-top"><div><span className="record-type">{title}</span><span className="record-id">{shortId(record.record_id, 23)}</span></div><time>{dateTime(record.timestamp)}</time></div>
        <div className="timeline-body">
          {record.record_type === "code_alert" && <><h3>{textValue(details.sink_symbol)}</h3><p>{textValue(details.file_path)} · {textValue(details.language)}</p><pre>{textValue(details.sliced_code)}</pre></>}
          {record.record_type === "flow_alert" && <><h3>{textValue(details.transport_protocol)} / {textValue(details.application_protocol)}</h3><p>{textValue(details.source_ip)} → {textValue(details.destination_ip)}:{textValue(details.destination_port)}</p></>}
          {record.record_type === "sandbox_verdict" && <><h3><span className={`status-pill ${verdictClass(verdict)}`}>{verdict || "UNKNOWN"}</span></h3><p>{textValue(details.sandbox_type)} · {textValue(details.execution_ms)} ms · {textValue(details.transferred_bytes)} bytes observed</p>{Array.isArray(details.invariant_results) && details.invariant_results.map((item, index) => <div className="invariant-row" key={index}>{JSON.stringify(item)}</div>)}</>}
          {!["code_alert", "flow_alert", "sandbox_verdict"].includes(record.record_type) && <p>{JSON.stringify(details)}</p>}
        </div>
        {score !== null && <div className="score-row"><span>DETECTOR SCORE</span><strong>{percentage(score)}</strong><div className="score-track"><i style={{ width: `${Math.max(0, Math.min(100, score * 100))}%` }} /></div></div>}
        <div className="record-provenance">{Object.entries(record.provenance || {}).filter(([, value]) => Boolean(value)).map(([key, value]) => <span key={key}>{key}: {shortId(String(value), 16)}</span>)}</div>
        {record.evidence_refs.length > 0 && <div className="record-refs">{record.evidence_refs.map((ref) => <code key={ref}>{ref}</code>)}</div>}
      </div>
    </article>
  );
}
