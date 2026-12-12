"use client";

import Link from "next/link";
import { FormEvent, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { dateTime, shortId } from "@/lib/format";

type LoadState = "idle" | "loading" | "ready" | "error";
type CandidateRecord = {
  record_id: string;
  record_type: "code_static_candidate";
  scenario_id: string;
  timestamp?: string | null;
  evidence_refs: string[];
  provenance: {
    pr_id?: string | null;
    commit_sha?: string | null;
    build_id?: string | null;
    container_id?: string | null;
  };
  details: Record<string, unknown>;
};
function detail(record: CandidateRecord, key: string): string {
  const value = record.details[key];
  return typeof value === "string" || typeof value === "number" ? String(value) : "—";
}

function uniqueCount(records: CandidateRecord[], key: string): number {
  return new Set(records.map((record) => detail(record, key)).filter((value) => value !== "—")).size;
}

function isCandidateRecord(value: unknown): value is CandidateRecord {
  if (!value || typeof value !== "object") return false;
  const record = value as Record<string, unknown>;
  const provenance = record.provenance;
  const details = record.details;
  if (
    typeof record.record_id !== "string"
    || record.record_type !== "code_static_candidate"
    || typeof record.scenario_id !== "string"
    || !Array.isArray(record.evidence_refs)
    || !provenance || typeof provenance !== "object"
    || !details || typeof details !== "object"
    || "alert_id" in record
  ) return false;
  const candidateDetails = details as Record<string, unknown>;
  return (
    candidateDetails.candidate_status === "static_candidate_not_a_verdict"
    && candidateDetails.verified === false
    && candidateDetails.model_scored === false
    && !("source_code" in candidateDetails)
    && !("sliced_code" in candidateDetails)
    && !("evidence" in candidateDetails)
  );
}

export default function CodeCandidatesPage() {
  const [operatorToken, setOperatorToken] = useState("");
  const [records, setRecords] = useState<CandidateRecord[]>([]);
  const [state, setState] = useState<LoadState>("idle");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  async function requestCandidates() {
    if (!operatorToken.trim()) {
      setError("Enter the local dashboard operator token.");
      setState("error");
      return;
    }
    setState("loading");
    setError("");
    try {
      const response = await fetch("/api/code-candidates?limit=200", {
        method: "GET",
        headers: { Authorization: `Bearer ${operatorToken}` },
        cache: "no-store"
      });
      const payload: unknown = await response.json().catch(() => null);
      if (!response.ok) {
        const detail = payload && typeof payload === "object" && "detail" in payload
          && typeof payload.detail === "string" ? payload.detail : "Could not load candidate records.";
        throw new Error(response.status === 401 ? "Operator token was not accepted." : detail);
      }
      if (
        !payload || typeof payload !== "object"
        || !("records" in payload) || !Array.isArray(payload.records)
        || !("candidate_status" in payload)
        || payload.candidate_status !== "static_candidate_not_a_verdict"
        || !("alerts_created" in payload) || payload.alerts_created !== 0
      ) {
        throw new Error("SOC API returned an unexpected candidate response.");
      }
      if (!payload.records.every(isCandidateRecord)) {
        throw new Error("SOC API returned a record that is not a source-free, unverified static candidate.");
      }
      setRecords(payload.records);
      setState("ready");
    } catch (cause) {
      setRecords([]);
      setError(cause instanceof Error ? cause.message : "Unexpected dashboard API error.");
      setState("error");
    }
  }

  function loadCandidates(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void requestCandidates();
  }

  function clearSession() {
    setOperatorToken("");
    setRecords([]);
    setQuery("");
    setError("");
    setState("idle");
  }

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return records;
    return records.filter((record) => {
      const values = [
        record.record_id,
        record.scenario_id,
        ...Object.values(record.details).map((value) => String(value ?? "")),
        record.provenance.pr_id ?? "",
        record.provenance.commit_sha ?? "",
        record.provenance.build_id ?? "",
        record.provenance.container_id ?? ""
      ];
      return values.some((value) => value.toLowerCase().includes(needle));
    });
  }, [records, query]);

  return (
    <main className="app-shell">
      <Sidebar
        active="code-candidates"
        state={state === "loading" ? "loading" : state === "error" ? "error" : "ready"}
        subtitle="Private · token-gated inventory"
      />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> STATIC CODE CANDIDATES</div>
          <div className="topbar-right">
            <span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} />
            {state === "ready" ? "PRIVATE INVENTORY LOADED" : state === "error" ? "ACCESS / API ERROR" : state === "loading" ? "LOADING PRIVATE RECORDS" : "TOKEN REQUIRED"}
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">M2 · STATIC ANALYSIS CONTEXT</div>
              <h1>Code candidates</h1>
              <p>Source-free parser and rule candidates stored as private SOC evidence.</p>
            </div>
            <div className="heading-meta">READ-ONLY · NOT ALERTS OR VERDICTS</div>
          </div>

          <div className="analysis-notice candidate-notice">
            <strong>Context only — not a vulnerability verdict</strong>
            <span>These records are unverified static parser/rule candidates. They are not detector alerts, exploitability findings or model scores, and do not independently create incidents. Source snippets are not stored in the SOC candidate record.</span>
          </div>

          <form className="panel candidate-access-form" onSubmit={loadCandidates}>
            <div className="candidate-access-field">
              <label htmlFor="candidate-operator-token">LOCAL DASHBOARD OPERATOR TOKEN</label>
              <input
                id="candidate-operator-token"
                type="password"
                autoComplete="current-password"
                value={operatorToken}
                onChange={(event) => setOperatorToken(event.target.value)}
                placeholder="Enter the local operator token"
                aria-label="Local dashboard operator token"
              />
              <p className="field-help">Kept in page memory only; it is not written to local storage, cookies or the URL. The SOC read credential stays server-side.</p>
            </div>
            <button className="primary-button" type="submit" disabled={state === "loading"}>{state === "loading" ? "LOADING…" : "LOAD INVENTORY"}</button>
            <button className="secondary-button" type="button" onClick={clearSession}>CLEAR SESSION</button>
          </form>

          {state === "error" && <div className="panel empty-state error-state"><strong>Candidate inventory unavailable</strong><span>{error}</span></div>}
          {state === "loading" && <div className="panel empty-state"><span className="spinner" />Loading private candidate records…</div>}
          {state === "ready" && <>
            <div className="metric-grid">
              <Metric label="CANDIDATE RECORDS" value={records.length} hint="Context-only evidence" />
              <Metric label="REPOSITORIES" value={uniqueCount(records, "repository")} hint="Distinct repository names" />
              <Metric label="RULE IDS" value={uniqueCount(records, "rule_id")} hint="Static extractor rules" />
              <Metric label="ALERTS CREATED" value={0} hint="Invariant: candidate-only records" />
            </div>
            <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">STATIC ANALYSIS INVENTORY</div><h2>Candidate evidence <span className="count-chip">{visible.length}</span></h2></div>
                <div className="candidate-controls">
                  <input
                    className="search-input candidate-search"
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                    placeholder="Search repository, file, rule, PR or hash…"
                    aria-label="Search code candidates"
                  />
                  <button className="secondary-button" type="button" onClick={() => void requestCandidates()} disabled={state === "loading"}>REFRESH</button>
                </div>
              </div>
              {visible.length === 0 ? (
                <div className="empty-state"><strong>No candidate records found</strong><span>Run the local graph API with persist_candidates=true, then reload this private inventory.</span></div>
              ) : (
                <div className="candidate-table-wrap">
                  <table className="incident-table candidate-table">
                    <thead><tr><th>REPOSITORY / FILE</th><th>RULE / SINK</th><th>LANGUAGE / CATEGORY</th><th>BUILD / COMMIT</th><th>EXACT EVIDENCE HASH</th><th>RECORDED</th></tr></thead>
                    <tbody>
                      {visible.map((record) => (
                        <tr key={record.record_id}>
                          <td>
                            <strong className="incident-id">{detail(record, "repository")}</strong>
                            <small className="candidate-detail">{detail(record, "file_path")}:{detail(record, "line_start")}</small>
                            <small className="candidate-detail">{record.scenario_id} · {shortId(record.record_id, 28)}</small>
                          </td>
                          <td>
                            <strong>{detail(record, "rule_id")}</strong>
                            <small className="candidate-detail">{detail(record, "sink_symbol")}</small>
                          </td>
                          <td>
                            <span>{detail(record, "language")}</span>
                            <small className="candidate-detail">{detail(record, "category")}</small>
                            <small className="candidate-detail"><span className="status-pill status-neutral">NOT A VERDICT</span></small>
                          </td>
                          <td>
                            <div className="candidate-provenance">
                              <div>PR: {record.provenance.pr_id || "—"}</div>
                              <div>BUILD: {record.provenance.build_id || "—"}</div>
                              <div>COMMIT: {shortId(record.provenance.commit_sha || "—", 16)}</div>
                              <div>EXTRACTOR: {detail(record, "extractor_version")}</div>
                            </div>
                          </td>
                          <td>
                            <span className="candidate-hash" title={detail(record, "candidate_evidence_sha256")}>EVIDENCE {shortId(detail(record, "candidate_evidence_sha256"), 18)}</span>
                            <span className="candidate-hash" title={detail(record, "source_sha256")}>SOURCE {shortId(detail(record, "source_sha256"), 18)}</span>
                            <small className="candidate-detail">GRAPH {shortId(detail(record, "code_graph_id"), 14)}</small>
                          </td>
                          <td><span className="number-cell">{dateTime(record.timestamp)}</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <div className="panel-foot"><span>SHOWING {visible.length} OF {records.length} CANDIDATES</span><span>NO SOURCE SNIPPETS · NO AUTO-TRIAGE · NO ALERTS</span></div>
            </section>
          </>}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · LOCAL PRIVATE INVENTORY</span><span>STATIC CANDIDATES ARE NOT SECURITY VERDICTS</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value, hint }: { label: string; value: number; hint: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div><div className="metric-hint">{hint}</div></div>;
}
