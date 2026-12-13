"use client";

import { useState } from "react";
import Sidebar from "@/components/Sidebar";

type LiveOverview = {
  mode: "LIVE";
  tenant_id: "LIVE";
  telemetry_events: number;
  alerts: number;
  incidents: number;
  needs_human: number;
  worker: {
    last_seen: string | null;
    processed_count: number;
    quarantined_count: number;
  };
};

type LiveIncident = {
  incident_id: string;
  scenario_id: string;
  status: string;
  title: string;
  rationale: string;
  confidence: string | number;
  matched_keys: string[];
  severity: string;
  severity_score: number;
  case_status: string;
  assigned_to: string | null;
  sla_due_at: string | null;
  acknowledged_at: string | null;
  resolved_at: string | null;
  created_at: string;
};

type LoadState = "locked" | "loading" | "ready" | "error";

const caseStates = ["NEW", "ACKNOWLEDGED", "INVESTIGATING", "ESCALATED", "RESOLVED", "CLOSED"];

export default function LiveWorkspacePage() {
  const [token, setToken] = useState("");
  const [state, setState] = useState<LoadState>("locked");
  const [overview, setOverview] = useState<LiveOverview | null>(null);
  const [incidents, setIncidents] = useState<LiveIncident[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [drafts, setDrafts] = useState<Record<string, { case_status: string; assigned_to: string }>>({});
  const [saving, setSaving] = useState("");

  async function load() {
    setState("loading");
    setError("");
    setNotice("");
    try {
      const headers = { Authorization: "Bearer " + token };
      const [overviewResponse, incidentsResponse] = await Promise.all([
        fetch("/api/live/overview", { headers, cache: "no-store" }),
        fetch("/api/live/incidents?limit=100", { headers, cache: "no-store" }),
      ]);
      const overviewBody = await overviewResponse.json();
      const incidentsBody = await incidentsResponse.json();
      if (!overviewResponse.ok) throw new Error(overviewBody.detail || "Could not load LIVE overview.");
      if (!incidentsResponse.ok) throw new Error(incidentsBody.detail || "Could not load LIVE incidents.");
      if (overviewBody.mode !== "LIVE" || overviewBody.tenant_id !== "LIVE"
          || incidentsBody.mode !== "LIVE" || incidentsBody.tenant_id !== "LIVE") {
        throw new Error("Backend returned an unexpected tenant or runtime mode.");
      }
      const items = Array.isArray(incidentsBody.items) ? incidentsBody.items as LiveIncident[] : [];
      setOverview(overviewBody as LiveOverview);
      setIncidents(items);
      setDrafts(Object.fromEntries(items.map((item) => [
        item.incident_id,
        { case_status: item.case_status || "NEW", assigned_to: item.assigned_to || "" },
      ])));
      setState("ready");
    } catch (cause) {
      setOverview(null);
      setIncidents([]);
      setError(cause instanceof Error ? cause.message : "Unexpected LIVE API error.");
      setState("error");
    }
  }

  async function refreshIncidents() {
    const response = await fetch("/api/live/incidents?limit=100", {
      headers: { Authorization: "Bearer " + token },
      cache: "no-store",
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || "Could not refresh case queue.");
    if (body.mode !== "LIVE" || body.tenant_id !== "LIVE") throw new Error("Unexpected tenant in case queue.");
    const items = Array.isArray(body.items) ? body.items as LiveIncident[] : [];
    setIncidents(items);
    setDrafts(Object.fromEntries(items.map((item) => [
      item.incident_id,
      { case_status: item.case_status || "NEW", assigned_to: item.assigned_to || "" },
    ])));
  }

  async function saveCase(incidentId: string) {
    const draft = drafts[incidentId];
    if (!draft) return;
    setSaving(incidentId);
    setError("");
    setNotice("");
    const incident = incidents.find((item) => item.incident_id === incidentId);
    const payload: Record<string, string> = {};
    if (incident && draft.case_status !== incident.case_status) payload.case_status = draft.case_status;
    if ((draft.assigned_to || "") !== (incident?.assigned_to || "")) {
      payload.assigned_to = draft.assigned_to;
    }
    if (Object.keys(payload).length === 0) {
      setSaving("");
      setNotice("No case changes to save.");
      return;
    }
    try {
      const response = await fetch(
        "/api/live/incidents/" + encodeURIComponent(incidentId) + "/case",
        {
          method: "PATCH",
          headers: {
            Authorization: "Bearer " + token,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
          cache: "no-store",
        },
      );
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Case update was rejected.");
      if (body.mode !== "LIVE" || body.tenant_id !== "LIVE"
          || body.machine_verdict !== incident?.status) {
        throw new Error("Case update response failed tenant or machine-verdict integrity checks.");
      }
      await refreshIncidents();
      setNotice("Case updated and audit entry written. Machine I-C-J verdict remains " + body.machine_verdict + ".");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected case update error.");
    } finally {
      setSaving("");
    }
  }

  function lock() {
    setToken("");
    setOverview(null);
    setIncidents([]);
    setDrafts({});
    setError("");
    setNotice("");
    setState("locked");
  }

  const workerFresh = Boolean(
    overview?.worker.last_seen
    && Date.now() - new Date(overview.worker.last_seen).getTime() < 90_000,
  );

  return (
    <main className="app-shell">
      <Sidebar
        active="live"
        state={state === "ready" ? "ready" : state === "loading" ? "loading" : "error"}
        subtitle="Separate LIVE tenant · JWT/RBAC secured"
      />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">WORKSPACE <span>/</span> LIVE OPERATIONS</div>
          <div className="topbar-right">
            <span className={state === "ready" && workerFresh ? "live-indicator" : "error-indicator"} />
            {state === "ready" ? (workerFresh ? "LIVE WORKER ONLINE" : "LIVE WORKER STALE") : "LIVE DATA LOCKED"}
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">SEPARATE LIVE DATA PLANE</div>
              <h1>Live operations</h1>
              <p>Authenticated LIVE telemetry, evidence, incidents and analyst case management.</p>
            </div>
            <div className="heading-meta"><span className="pulse-dot" /> TENANT: LIVE <span className="meta-separator">·</span> NO DEMO JOIN</div>
          </div>

          <section className="panel mini-panel" style={{ marginBottom: 20 }}>
            <div className="eyebrow">OPERATOR ACCESS</div>
            <h3>Connect with operator JWT</h3>
            <p className="policy-line">Enter a short-lived token issued by the configured identity provider. It is held in page memory and forwarded to the API, which validates signature, issuer, audience, tenant and role.</p>
            <div className="table-actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
              <input
                className="search-input"
                type="password"
                autoComplete="off"
                spellCheck={false}
                value={token}
                onChange={(event) => setToken(event.target.value)}
                onKeyDown={(event) => { if (event.key === "Enter" && token.length >= 40) void load(); }}
                placeholder="LIVE operator JWT"
                aria-label="LIVE operator JWT"
              />
              <button className="secondary-button" onClick={() => void load()} disabled={token.length < 40 || state === "loading"}>
                {state === "loading" ? "CONNECTING…" : "CONNECT"}
              </button>
              {state === "ready" && <button className="secondary-button" onClick={lock}>LOCK VIEW</button>}
            </div>
            {state === "error" && <div className="empty-state error-state"><strong>LIVE view unavailable</strong><span>{error}</span></div>}
            {state === "locked" && <div className="muted-text" style={{ marginTop: 12 }}>No LIVE data is requested until the operator connects.</div>}
          </section>

          {overview && state === "ready" && (
            <>
              {error && <div className="empty-state error-state"><strong>Operation failed</strong><span>{error}</span></div>}
              {notice && <div className="analysis-notice"><strong>Case update</strong><span>{notice}</span></div>}
              <div className="metric-grid">
                <Metric label="TELEMETRY EVENTS" value={overview.telemetry_events} />
                <Metric label="TYPED ALERTS" value={overview.alerts} />
                <Metric label="LIVE INCIDENTS" value={overview.incidents} />
                <Metric label="NEEDS HUMAN" value={overview.needs_human} />
              </div>

              <section className="panel incident-panel">
                <div className="panel-header">
                  <div><div className="eyebrow">DURABLE INCIDENT & CASE QUEUE</div><h2>Live incidents <span className="count-chip">{incidents.length}</span></h2></div>
                  <span className="heading-meta">JWT ROLE GATES · AUDITED CASE UPDATES</span>
                </div>
                {incidents.length === 0 ? (
                  <div className="empty-state"><div className="empty-icon">⌁</div><strong>No LIVE incidents yet</strong><span>Telemetry and alerts may be accepted, but incident creation requires explicit correlated code/flow evidence. This empty state is not a detector pass.</span></div>
                ) : (
                  <div className="incident-table-wrap">
                    <table className="incident-table">
                      <thead><tr><th>INCIDENT / MACHINE VERDICT</th><th>SEVERITY / SLA</th><th>CASE STATE / ASSIGNEE</th><th>PROVENANCE KEYS</th><th>CREATED</th></tr></thead>
                      <tbody>
                        {incidents.map((incident) => {
                          const draft = drafts[incident.incident_id] || {
                            case_status: incident.case_status || "NEW",
                            assigned_to: incident.assigned_to || "",
                          };
                          const terminal = incident.case_status === "CLOSED";
                          return (
                            <tr key={incident.incident_id}>
                              <td>
                                <span className="incident-id">{incident.incident_id}</span>
                                <small className="table-sub">{incident.title}</small>
                                <span className="status-pill status-review">I-C-J: {incident.status}</span>
                              </td>
                              <td>
                                <span className={"severity-pill severity-" + (incident.severity || "medium")}>{incident.severity || "medium"}</span>
                                <small className="table-sub">SLA due: {incident.sla_due_at ? new Date(incident.sla_due_at).toLocaleString() : "Not set"}</small>
                              </td>
                              <td>
                                <select
                                  className="case-select"
                                  value={draft.case_status}
                                  disabled={saving === incident.incident_id || terminal}
                                  onChange={(event) => setDrafts((prev) => ({
                                    ...prev,
                                    [incident.incident_id]: { ...draft, case_status: event.target.value },
                                  }))}
                                  aria-label={"Case status for " + incident.incident_id}
                                >
                                  {caseStates.map((value) => <option key={value} value={value}>{value}</option>)}
                                </select>
                                <input
                                  className="case-assignee"
                                  value={draft.assigned_to}
                                  maxLength={256}
                                  disabled={saving === incident.incident_id || terminal}
                                  onChange={(event) => setDrafts((prev) => ({
                                    ...prev,
                                    [incident.incident_id]: { ...draft, assigned_to: event.target.value },
                                  }))}
                                  placeholder="Assign analyst"
                                  aria-label={"Assignee for " + incident.incident_id}
                                />
                                <button
                                  className="secondary-button case-save"
                                  disabled={saving === incident.incident_id || terminal}
                                  onClick={() => void saveCase(incident.incident_id)}
                                >
                                  {saving === incident.incident_id ? "SAVING…" : "SAVE CASE"}
                                </button>
                              </td>
                              <td>{Array.isArray(incident.matched_keys) ? incident.matched_keys.join(", ") : "—"}</td>
                              <td>{new Date(incident.created_at).toLocaleString()}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
                <div className="panel-foot"><span>SHOWING {incidents.length} LIVE INCIDENTS</span><span>MACHINE VERDICT AND CASE WORKFLOW ARE SEPARATE</span></div>
              </section>

              <div className="bottom-grid">
                <section className="panel mini-panel"><div className="eyebrow">CONTINUOUS CONSUMER</div><h3>{workerFresh ? "Worker heartbeat fresh" : "Worker heartbeat stale or missing"}</h3><div className="layer-row"><span className="layer-dot soc" /> Processed <span className="layer-detail">{overview.worker.processed_count}</span></div><div className="layer-row"><span className="layer-dot flow" /> Quarantined <span className="layer-detail">{overview.worker.quarantined_count}</span></div><p className="policy-line">Last heartbeat: {overview.worker.last_seen ? new Date(overview.worker.last_seen).toLocaleString() : "Not yet recorded"}.</p></section>
                <section className="panel mini-panel"><div className="eyebrow">DATA BOUNDARY</div><h3>LIVE only</h3><p className="policy-line">Separate PostgreSQL and object buckets, separate Kafka topics and distinct client certificates. The DEMO SQLite evidence store is never queried.</p><p className="policy-line">High-impact SOAR playbooks remain disabled. The LIVE case workflow cannot execute containment or revoke credentials.</p></section>
              </div>
            </>
          )}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · LIVE DATA PLANE</span><span>SEPARATE TENANT · JWT/RBAC CONTROLLED</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return <div className="metric-card metric-neutral"><div className="metric-label">{label}</div><div className="metric-value">{value.toLocaleString()}</div><div className="metric-hint">Durable LIVE records</div></div>;
}
