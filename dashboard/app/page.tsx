"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { dateTime, shortId, verdictClass } from "@/lib/format";
import type { Incident } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";

export default function DashboardPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("ALL");

  async function loadIncidents() {
    setState("loading");
    setError("");
    try {
      const response = await fetch("/api/incidents?limit=200", { cache: "no-store" });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not load SOC incidents");
      setIncidents(Array.isArray(payload) ? payload : []);
      setState("ready");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected API error");
      setState("error");
    }
  }

  useEffect(() => {
    void loadIncidents();
  }, []);

  const counts = useMemo(() => ({
    total: incidents.length,
    escalated: incidents.filter((item) => item.decision?.final_verdict === "ESCALATE_BLOCK").length,
    review: incidents.filter((item) => item.decision?.final_verdict === "NEEDS_HUMAN").length,
    dismissed: incidents.filter((item) => item.decision?.final_verdict === "DISMISS_FP").length
  }), [incidents]);

  const visible = useMemo(() => {
    const lowered = query.trim().toLowerCase();
    return incidents.filter((item) => {
      const verdict = item.decision?.final_verdict || "UNTRIAGED";
      const matchesFilter = filter === "ALL" || verdict === filter;
      const matchesQuery = !lowered
        || item.scenario_id.toLowerCase().includes(lowered)
        || item.incident_id.toLowerCase().includes(lowered)
        || item.linked_alert_ids.some((id) => id.toLowerCase().includes(lowered));
      return matchesFilter && matchesQuery;
    });
  }, [incidents, query, filter]);

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <Link href="/" className="brand">
          <span className="brand-mark"><i /><i /><i /></span>
          <span><strong>CHAIN2WIRE</strong><small>SECURITY OPERATIONS</small></span>
        </Link>
        <div className="side-label">WORKSPACE</div>
        <Link href="/" className="nav-item active"><span className="nav-glyph">▦</span> Incident overview</Link>
        <div className="side-label">ANALYSIS</div>
        <div className="nav-item muted"><span className="nav-glyph">⌘</span> Provenance graph <em>API</em></div>
        <div className="nav-item muted"><span className="nav-glyph">◈</span> Verification lab <em>M4</em></div>
        <div className="nav-item muted"><span className="nav-glyph">≋</span> Model telemetry <em>M3</em></div>
        <div className="sidebar-footer">
          <span className={state === "ready" ? "connection-dot" : state === "error" ? "connection-dot disconnected" : "connection-dot checking"} />
          <span><strong>SYNTHETIC SOC DEMO</strong><small>{state === "ready" ? "Read-only · seeded fixtures" : state === "error" ? "Disconnected · retry required" : "Loading synthetic incidents…"}</small></span>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">WORKSPACE <span>/</span> INCIDENT OVERVIEW</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "DEMO DATA READY" : state === "error" ? "DEMO DATA UNAVAILABLE" : "CHECKING API"} <button className="icon-button" onClick={() => void loadIncidents()} aria-label="Refresh incidents">↻</button></div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">CROSS-LAYER THREAT MONITORING</div>
              <h1>Incident overview</h1>
              <p>Correlated code, encrypted-flow and deterministic verification evidence.</p>
            </div>
            <div className="heading-meta"><span className="pulse-dot" /> SQLITE EVIDENCE STORE <span className="meta-separator">·</span> AUTO-REFRESH OFF</div>
          </div>

          <div className="metric-grid">
            <Metric label="TOTAL INCIDENTS" value={counts.total} tone="neutral" hint="Correlated scenarios" />
            <Metric label="ESCALATE / BLOCK" value={counts.escalated} tone="danger" hint="Positive verification path" />
            <Metric label="NEEDS HUMAN" value={counts.review} tone="review" hint="Incomplete or ambiguous" />
            <Metric label="DISMISSED" value={counts.dismissed} tone="safe" hint="Verified low-risk cases" />
          </div>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">EVIDENCE QUEUE</div><h2>Correlated incidents <span className="count-chip">{visible.length}</span></h2></div>
              <div className="table-actions">
                <input className="search-input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search scenario, incident or alert…" aria-label="Search incidents" />
                <select className="filter-select" value={filter} onChange={(event) => setFilter(event.target.value)} aria-label="Filter by disposition">
                  <option value="ALL">All dispositions</option>
                  <option value="ESCALATE_BLOCK">Escalate / block</option>
                  <option value="NEEDS_HUMAN">Needs human</option>
                  <option value="DISMISS_FP">Dismissed</option>
                  <option value="UNTRIAGED">Untriaged</option>
                </select>
              </div>
            </div>
            {state === "loading" && <div className="empty-state"><span className="spinner" />Loading incident evidence…</div>}
            {state === "error" && <div className="empty-state error-state"><strong>Could not reach the SOC API</strong><span>{error}</span><button className="secondary-button" onClick={() => void loadIncidents()}>Retry connection</button></div>}
            {state === "ready" && visible.length === 0 && <div className="empty-state"><div className="empty-icon">⌁</div><strong>No matching incidents</strong><span>The hosted dashboard is preloaded with synthetic research scenarios. No real traffic or production alerts are present.</span></div>}
            {state === "ready" && visible.length > 0 && (
              <div className="incident-table-wrap">
                <table className="incident-table">
                  <thead><tr><th>INCIDENT / SCENARIO</th><th>LINKED ALERTS</th><th>PROVENANCE LINKS</th><th>DISPOSITION</th><th>CONFIDENCE</th><th>OPEN</th></tr></thead>
                  <tbody>
                    {visible.map((incident) => (
                      <tr key={incident.incident_id}>
                        <td><Link className="incident-id" href={`/incidents/${encodeURIComponent(incident.incident_id)}`}>{shortId(incident.incident_id, 23)}</Link><small className="table-sub">{incident.scenario_id}</small></td>
                        <td><span className="number-cell">{incident.linked_alert_ids.length.toString().padStart(2, "0")}</span><small className="table-sub">{incident.code_alert_ids.length} code · {incident.flow_alert_ids.length} flow</small></td>
                        <td><span className="number-cell">{incident.edges.length.toString().padStart(2, "0")}</span><small className="table-sub">explicit evidence edges</small></td>
                        <td><StatusPill verdict={incident.decision?.final_verdict || "UNTRIAGED"} /></td>
                        <td>{incident.decision ? <><span className="number-cell">{(incident.decision.confidence * 100).toFixed(0)}%</span><small className="table-sub">policy weight</small></> : <span className="muted-text">Pending</span>}</td>
                        <td><Link className="open-link" href={`/incidents/${encodeURIComponent(incident.incident_id)}`}>VIEW <span>↗</span></Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="panel-foot"><span>SHOWING {visible.length} OF {incidents.length} INCIDENTS</span><span>DECISIONS ARE EVIDENCE-GATED · NOT MODEL PROBABILITIES</span></div>
          </section>

          <div className="bottom-grid">
            <section className="panel mini-panel"><div className="eyebrow">PIPELINE STATUS</div><h3>Evidence layers</h3><div className="layer-row"><span className="layer-dot code" /> Code graph <span className="layer-detail">M2 · optional checkpoint</span></div><div className="layer-row"><span className="layer-dot flow" /> Encrypted flow <span className="layer-detail">M3 · optional checkpoint</span></div><div className="layer-row"><span className="layer-dot sandbox" /> Deterministic verifier <span className="layer-detail">M4 · synthetic fixtures</span></div><div className="layer-row"><span className="layer-dot soc" /> Dialectical SOC <span className="layer-detail">M5 · active</span></div></section>
            <section className="panel mini-panel"><div className="eyebrow">DECISION POLICY</div><h3>Automatic disposition gates</h3><p className="policy-line"><b className="policy-danger">ESCALATE</b> Explicit code↔flow provenance plus linked positive verification.</p><p className="policy-line"><b className="policy-safe">DISMISS</b> Linked NO_EXPLOIT plus low detector scores and no unresolved challenge.</p><p className="policy-line"><b className="policy-review">HUMAN</b> Missing, orphaned, failed or contradictory evidence.</p></section>
          </div>
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>PUBLIC READ-ONLY DEMO · SYNTHETIC EVIDENCE ONLY</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value, tone, hint }: { label: string; value: number; tone: string; hint: string }) {
  return <div className={`metric-card metric-${tone}`}><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div><div className="metric-hint">{hint}</div></div>;
}

function StatusPill({ verdict }: { verdict: string }) {
  const labels: Record<string, string> = {
    ESCALATE_BLOCK: "ESCALATE / BLOCK",
    NEEDS_HUMAN: "NEEDS HUMAN",
    DISMISS_FP: "DISMISSED",
    UNTRIAGED: "UNTRIAGED"
  };
  return <span className={`status-pill ${verdictClass(verdict)}`}>{labels[verdict] || verdict}</span>;
}
