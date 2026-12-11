"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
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
  };
};

type SearchResponse = {
  items: SecurityTelemetryRecord[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

type LoadState = "loading" | "ready" | "error";
const PAGE_SIZE = 100;

function localDateStart(value: string): string {
  return new Date(value + "T00:00:00").toISOString();
}
function localDateEnd(value: string): string {
  return new Date(value + "T23:59:59").toISOString();
}

export default function TelemetryPage() {
  const [records, setRecords] = useState<SecurityTelemetryRecord[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [outcome, setOutcome] = useState("all");
  const [severityMin, setSeverityMin] = useState("");
  const [severityMax, setSeverityMax] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);

  async function loadRecords(nextOffset = 0, ignoreFilters = false) {
    setState("loading");
    setError("");
    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(nextOffset)
      });
      if (!ignoreFilters && query.trim()) params.set("q", query.trim());
      if (!ignoreFilters && category.trim()) params.set("category", category.trim());
      if (!ignoreFilters && outcome !== "all") params.set("outcome", outcome);
      if (!ignoreFilters && severityMin !== "") params.set("severity_min", severityMin);
      if (!ignoreFilters && severityMax !== "") params.set("severity_max", severityMax);
      if (!ignoreFilters && startDate) params.set("start_time", localDateStart(startDate));
      if (!ignoreFilters && endDate) params.set("end_time", localDateEnd(endDate));

      const response = await fetch("/api/telemetry/events?" + params.toString(), { cache: "no-store" });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not search normalized telemetry.");
      const result = payload as SearchResponse;
      setRecords(Array.isArray(result.items) ? result.items : []);
      setTotal(Number.isFinite(result.total) ? result.total : 0);
      setOffset(result.offset || 0);
      setHasMore(Boolean(result.has_more));
      setState("ready");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected SOC API error.");
      setState("error");
    }
  }

  useEffect(() => {
    void loadRecords(0);
    // Load the first page once; filters are applied only when the analyst submits the form.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function applyFilters(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadRecords(0);
  }

  const currentStart = total === 0 ? 0 : offset + 1;
  const currentEnd = Math.min(offset + records.length, total);

  return (
    <main className="app-shell">
      <Sidebar active="telemetry" state={state === "error" ? "error" : state === "loading" ? "loading" : "ready"} subtitle="Imported telemetry · context only" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> TELEMETRY RECORDS</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "TELEMETRY FEED READY" : state === "error" ? "API UNAVAILABLE" : "SEARCHING TELEMETRY"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">NORMALIZED SECURITY EVENTS</div><h1>Telemetry records</h1><p>Search all imported SOC telemetry, with filtering and pagination performed by the evidence store.</p></div>
            <Link className="primary-button" href="/ingest">IMPORT TELEMETRY</Link>
          </div>
          <section className="analysis-notice">
            <strong>Raw telemetry is context, not an incident verdict.</strong>
            <span>Only explicitly linked security alerts and deterministic verification evidence can enter the incident decision path. Missing source timestamps and timezone-naive timestamps are marked so they are not mistaken for precise event time.</span>
          </section>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">SERVER-SIDE SEARCH & FILTER</div><h2>Imported events <span className="count-chip">{total.toLocaleString()}</span></h2></div>
              <span className="field-help">100 records per page</span>
            </div>
            <form className="ingest-form" onSubmit={applyFilters}>
              <label className="field-label" htmlFor="telemetry-query">Search source, host, user, process, IP, message or provenance ID</label>
              <input id="telemetry-query" className="search-input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="hostname, username, IP, commit SHA…" maxLength={128} />
              <div className="table-actions">
                <label className="field-help">Category<input className="search-input" value={category} onChange={(event) => setCategory(event.target.value)} placeholder="e.g. authentication" maxLength={64} /></label>
                <label className="field-help">Outcome<select className="filter-select" value={outcome} onChange={(event) => setOutcome(event.target.value)}><option value="all">All outcomes</option><option value="success">Success</option><option value="failure">Failure</option><option value="unknown">Unknown</option></select></label>
                <label className="field-help">Severity min<input className="filter-input" type="number" min="0" max="10" value={severityMin} onChange={(event) => setSeverityMin(event.target.value)} /></label>
                <label className="field-help">Severity max<input className="filter-input" type="number" min="0" max="10" value={severityMax} onChange={(event) => setSeverityMax(event.target.value)} /></label>
                <label className="field-help">From (local date)<input className="filter-input" type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} /></label>
                <label className="field-help">To (local date)<input className="filter-input" type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} /></label>
                <button className="primary-button" type="submit" disabled={state === "loading"}>SEARCH</button>
                <button className="secondary-button" type="button" disabled={state === "loading"} onClick={() => {
                  setQuery(""); setCategory(""); setOutcome("all"); setSeverityMin(""); setSeverityMax(""); setStartDate(""); setEndDate("");
                  void loadRecords(0, true);
                }}>CLEAR</button>
              </div>
            </form>
            {state === "loading" && <div className="empty-state"><span className="spinner" />Searching normalized telemetry…</div>}
            {state === "error" && <div className="empty-state error-state"><strong>Could not load telemetry records</strong><span>{error}</span><button className="secondary-button" onClick={() => void loadRecords(offset)}>Retry</button></div>}
            {state === "ready" && records.length === 0 && (
              <div className="empty-state">
                <strong>No matching telemetry records</strong>
                <span>Try a wider time window or fewer filters. Import a supported local file to populate this view; the hosted Render workspace remains read-only.</span>
                <Link href="/ingest" className="incident-id">Open telemetry import</Link>
              </div>
            )}
            {state === "ready" && records.length > 0 && (
              <div className="incident-table-wrap">
                <table className="incident-table">
                  <thead><tr><th>EVENT / TIME</th><th>SOURCE</th><th>CATEGORY / ACTION</th><th>HOST / USER</th><th>NETWORK</th><th>PROVENANCE</th><th>SEVERITY</th><th>OUTCOME</th></tr></thead>
                  <tbody>
                    {records.map((record) => {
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
            <div className="panel-foot">
              <span>SHOWING {currentStart}–{currentEnd} OF {total.toLocaleString()} EVENTS</span>
              <div className="table-actions">
                <button className="secondary-button" disabled={state === "loading" || offset === 0} onClick={() => void loadRecords(Math.max(0, offset - PAGE_SIZE))}>PREVIOUS</button>
                <button className="secondary-button" disabled={state === "loading" || !hasMore} onClick={() => void loadRecords(offset + PAGE_SIZE)}>NEXT</button>
              </div>
              <span>CONTEXT ONLY · NO PAYLOAD STORAGE</span>
            </div>
          </section>
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>REAL USER IMPORTS ONLY · SYNTHETIC FIXTURES EXCLUDED</span></footer>
        </div>
      </section>
    </main>
  );
}
