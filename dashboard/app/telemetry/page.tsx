"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { dateTime } from "@/lib/format";

type SecurityTelemetryRecord = {
  record_id: string;
  record_type: string;
  scenario_id: string;
  timestamp: string;
  provenance?: {
    pr_id?: string | null;
    commit_sha?: string | null;
    build_id?: string | null;
    container_id?: string | null;
  };
  details: {
    source_name?: string | null;
    source_format?: string | null;
    category?: string | null;
    action?: string | null;
    severity?: number | null;
    outcome?: string | null;
    host_name?: string | null;
    user_name?: string | null;
    process_name?: string | null;
    source_ip?: string | null;
    destination_ip?: string | null;
    source_port?: number | null;
    destination_port?: number | null;
    protocol?: string | null;
    message?: string | null;
    timestamp_quality?: string | null;
    canonical_record_sha256?: string | null;
    attributes?: Record<string, unknown>;
  };
};

type LoadState = "loading" | "ready" | "error";

export default function TelemetryPage() {
  const [records, setRecords] = useState<SecurityTelemetryRecord[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");

  async function loadRecords() {
    setState("loading");
    setError("");
    try {
      const response = await fetch("/api/telemetry/events?limit=200", { cache: "no-store" });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not load normalized telemetry.");
      setRecords(Array.isArray(payload) ? payload : []);
      setState("ready");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected SOC API error.");
      setState("error");
    }
  }

  useEffect(() => {
    void loadRecords();
  }, []);

  const categories = Array.from(new Set(records.map((record) => record.details.category || "unknown"))).sort();
  const needle = query.trim().toLowerCase();
  const visible = records.filter((record) => {
    const d = record.details;
    const categoryMatches = category === "all" || (d.category || "unknown") === category;
    const queryMatches = !needle || [
      record.record_id, record.scenario_id, d.source_name, d.category, d.action,
      d.host_name, d.user_name, d.process_name, d.source_ip, d.destination_ip,
      d.message, d.canonical_record_sha256,
      record.provenance?.pr_id, record.provenance?.commit_sha,
      record.provenance?.build_id, record.provenance?.container_id
    ].some((value) => String(value || "").toLowerCase().includes(needle));
    return categoryMatches && queryMatches;
  });

  return (
    <main className="app-shell">
      <Sidebar active="telemetry" state={state === "error" ? "error" : state === "loading" ? "loading" : "ready"} subtitle="Imported telemetry · context only" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> TELEMETRY RECORDS</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "TELEMETRY FEED READY" : state === "error" ? "API UNAVAILABLE" : "LOADING TELEMETRY"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">NORMALIZED SECURITY EVENTS</div><h1>Telemetry records</h1><p>Search imported security context independently of incident decisions.</p></div>
            <Link className="primary-button" href="/ingest">IMPORT TELEMETRY</Link>
          </div>
          <section className="analysis-notice">
            <strong>Raw telemetry is context, not an incident verdict.</strong>
            <span>Only explicitly linked security alerts and deterministic verification evidence can enter the incident decision path. Missing source timestamps and timezone-naive timestamps are visibly marked so they are not mistaken for precise event time.</span>
          </section>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">SEARCH & FILTER</div><h2>Imported events <span className="count-chip">{visible.length}</span></h2></div>
              <div className="table-actions">
                <input className="search-input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search source, host, user, IP…" aria-label="Search telemetry records" />
                <select className="filter-select" value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by event category">
                  <option value="all">All categories</option>
                  {categories.map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
                <button className="secondary-button" onClick={() => void loadRecords()} disabled={state === "loading"}>REFRESH</button>
              </div>
            </div>
            {state === "loading" && <div className="empty-state"><span className="spinner" />Loading imported telemetry…</div>}
            {state === "error" && <div className="empty-state error-state"><strong>Could not load telemetry records</strong><span>{error}</span><button className="secondary-button" onClick={() => void loadRecords()}>Retry</button></div>}
            {state === "ready" && visible.length === 0 && (
              <div className="empty-state">
                <strong>No matching telemetry records</strong>
                <span>Import a supported local file to populate this view. The hosted Render workspace is deliberately empty and does not accept uploads.</span>
                <Link href="/ingest" className="incident-id">Open telemetry import</Link>
              </div>
            )}
            {state === "ready" && visible.length > 0 && (
              <div className="incident-table-wrap">
                <table className="incident-table">
                  <thead><tr><th>EVENT / TIME</th><th>SOURCE</th><th>CATEGORY / ACTION</th><th>HOST / USER</th><th>NETWORK</th><th>PROVENANCE</th><th>SEVERITY</th><th>OUTCOME</th></tr></thead>
                  <tbody>
                    {visible.map((record) => {
                      const d = record.details;
                      return (
                        <tr key={record.record_id}>
                          <td><span className="incident-id">{record.record_id.slice(0, 25)}</span><small className="table-sub">{dateTime(record.timestamp)} · {d.timestamp_quality || "unknown time quality"}</small></td>
                          <td><strong>{d.source_name || "—"}</strong><small className="table-sub">{d.source_format || "unknown format"}</small></td>
                          <td><strong>{d.category || "unknown"}</strong><small className="table-sub">{d.action || d.message || "—"}</small></td>
                          <td>{d.host_name || "—"}<small className="table-sub">{d.user_name || "—"}</small></td>
                          <td><span className="number-cell">{d.source_ip || "—"}{d.source_port ? ":" + d.source_port : ""}</span><small className="table-sub">to {d.destination_ip || "—"}{d.destination_port ? ":" + d.destination_port : ""}</small></td>
                          <td>
                            <small>PR: {record.provenance?.pr_id || "—"}</small>
                            <small className="table-sub">Commit: {record.provenance?.commit_sha?.slice(0, 12) || "—"}</small>
                            <small className="table-sub">Build: {record.provenance?.build_id || "—"}</small>
                            <small className="table-sub">Container: {record.provenance?.container_id?.slice(0, 16) || "—"}</small>
                          </td>
                          <td><span className="number-cell">{d.severity ?? "—"}</span></td>
                          <td>{d.outcome || "unknown"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
            <div className="panel-foot"><span>SHOWING {visible.length} OF {records.length} NORMALIZED EVENTS</span><span>CONTEXT ONLY · NO PAYLOAD STORAGE</span></div>
          </section>
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>REAL USER IMPORTS ONLY · SYNTHETIC FIXTURES EXCLUDED</span></footer>
        </div>
      </section>
    </main>
  );
}
