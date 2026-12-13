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
  created_at: string;
};

type LoadState = "locked" | "loading" | "ready" | "error";

export default function LiveWorkspacePage() {
  const [token, setToken] = useState("");
  const [state, setState] = useState<LoadState>("locked");
  const [overview, setOverview] = useState<LiveOverview | null>(null);
  const [incidents, setIncidents] = useState<LiveIncident[]>([]);
  const [error, setError] = useState("");

  async function load() {
    setState("loading");
    setError("");
    try {
      const headers = { Authorization: "Bearer " + token };
      const [overviewResponse, incidentsResponse] = await Promise.all([
        fetch("/api/live/overview", { headers, cache: "no-store" }),
        fetch("/api/live/incidents?limit=100", { headers, cache: "no-store" }),
      ]);
      const overviewBody = await overviewResponse.json();
      const incidentsBody = await incidentsResponse.json();
      if (!overviewResponse.ok) {
        throw new Error(overviewBody.detail || "Could not load LIVE overview.");
      }
      if (!incidentsResponse.ok) {
        throw new Error(incidentsBody.detail || "Could not load LIVE incidents.");
      }
      if (overviewBody.mode !== "LIVE" || overviewBody.tenant_id !== "LIVE"
          || incidentsBody.mode !== "LIVE" || incidentsBody.tenant_id !== "LIVE") {
        throw new Error("Backend returned an unexpected tenant or runtime mode.");
      }
      setOverview(overviewBody as LiveOverview);
      setIncidents(Array.isArray(incidentsBody.items) ? incidentsBody.items : []);
      setState("ready");
    } catch (cause) {
      setOverview(null);
      setIncidents([]);
      setError(cause instanceof Error ? cause.message : "Unexpected LIVE API error.");
      setState("error");
    }
  }

  function lock() {
    setToken("");
    setOverview(null);
    setIncidents([]);
    setError("");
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
        subtitle="Separate LIVE tenant · read-only view"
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
              <p>Authenticated, read-only view of durable LIVE telemetry, evidence and incidents.</p>
            </div>
            <div className="heading-meta"><span className="pulse-dot" /> TENANT: LIVE <span className="meta-separator">·</span> NO DEMO JOIN</div>
          </div>

          <section className="panel mini-panel" style={{ marginBottom: 20 }}>
            <div className="eyebrow">OPERATOR ACCESS</div>
            <h3>Unlock LIVE read view</h3>
            <p className="policy-line">Enter an operator JWT issued by the configured identity provider. It remains in page memory only and is forwarded to the LIVE API, which enforces signature, tenant and role claims.</p>
            <div className="table-actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
              <input
                className="search-input"
                type="password"
                autoComplete="off"
                spellCheck={false}
                value={token}
                onChange={(event) => setToken(event.target.value)}
                onKeyDown={(event) => { if (event.key === "Enter" && token.length >= 32) void load(); }}
                placeholder="LIVE operator JWT"
                aria-label="LIVE dashboard access token"
              />
              <button className="secondary-button" onClick={() => void load()} disabled={token.length < 32 || state === "loading"}>
                {state === "loading" ? "CONNECTING…" : "CONNECT"}
              </button>
              {state === "ready" && <button className="secondary-button" onClick={lock}>LOCK VIEW</button>}
            </div>
            {state === "error" && <div className="empty-state error-state"><strong>LIVE view unavailable</strong><span>{error}</span></div>}
            {state === "locked" && <div className="muted-text" style={{ marginTop: 12 }}>No LIVE data is requested until a valid operator token is entered.</div>}
          </section>

          {overview && state === "ready" && (
            <>
              <div className="metric-grid">
                <Metric label="TELEMETRY EVENTS" value={overview.telemetry_events} />
                <Metric label="TYPED ALERTS" value={overview.alerts} />
                <Metric label="LIVE INCIDENTS" value={overview.incidents} />
                <Metric label="NEEDS HUMAN" value={overview.needs_human} />
              </div>

              <section className="panel incident-panel">
                <div className="panel-header">
                  <div><div className="eyebrow">DURABLE INCIDENT QUEUE</div><h2>Live incidents <span className="count-chip">{incidents.length}</span></h2></div>
                  <span className="heading-meta">READ ONLY · NO SOAR ACTIONS</span>
                </div>
                {incidents.length === 0 ? (
                  <div className="empty-state"><div className="empty-icon">⌁</div><strong>No LIVE incidents yet</strong><span>Telemetry and alerts may be accepted, but incident creation requires explicit correlated code/flow evidence. This empty state is not a detector pass.</span></div>
                ) : (
                  <div className="incident-table-wrap">
                    <table className="incident-table">
                      <thead><tr><th>INCIDENT</th><th>SCENARIO</th><th>STATUS</th><th>PROVENANCE KEYS</th><th>CREATED</th></tr></thead>
                      <tbody>
                        {incidents.map((incident) => (
                          <tr key={incident.incident_id}>
                            <td><span className="incident-id">{incident.incident_id}</span><small className="table-sub">{incident.title}</small></td>
                            <td>{incident.scenario_id}</td>
                            <td><span className="status-pill status-review">{incident.status}</span></td>
                            <td>{Array.isArray(incident.matched_keys) ? incident.matched_keys.join(", ") : "—"}</td>
                            <td>{new Date(incident.created_at).toLocaleString()}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                <div className="panel-foot"><span>SHOWING {incidents.length} LIVE INCIDENTS</span><span>ALL CURRENT DISPOSITIONS REQUIRE HUMAN REVIEW</span></div>
              </section>

              <div className="bottom-grid">
                <section className="panel mini-panel"><div className="eyebrow">CONTINUOUS CONSUMER</div><h3>{workerFresh ? "Worker heartbeat fresh" : "Worker heartbeat stale or missing"}</h3><div className="layer-row"><span className="layer-dot soc" /> Processed <span className="layer-detail">{overview.worker.processed_count}</span></div><div className="layer-row"><span className="layer-dot flow" /> Quarantined <span className="layer-detail">{overview.worker.quarantined_count}</span></div><p className="policy-line">Last heartbeat: {overview.worker.last_seen ? new Date(overview.worker.last_seen).toLocaleString() : "Not yet recorded"}.</p></section>
                <section className="panel mini-panel"><div className="eyebrow">DATA BOUNDARY</div><h3>LIVE only</h3><p className="policy-line">Separate PostgreSQL and object buckets, separate Kafka topics and distinct client certificates. The DEMO SQLite evidence store is never queried.</p><p className="policy-line">This page is read-only. No response playbook, containment command or disposition update can be triggered here.</p></section>
              </div>
            </>
          )}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · LIVE DATA PLANE</span><span>SEPARATE TENANT · AUTHENTICATED READ ONLY</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return <div className="metric-card metric-neutral"><div className="metric-label">{label}</div><div className="metric-value">{value.toLocaleString()}</div><div className="metric-hint">Durable LIVE records</div></div>;
}
