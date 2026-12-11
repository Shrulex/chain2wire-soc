"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { arrayValue, detailText, loadEvidenceSnapshot, numberValue, type EvidenceSnapshot } from "@/lib/load-evidence";
import { dateTime, shortId, verdictClass } from "@/lib/format";
import type { EvidenceRecord } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";
type VerificationRow = { record: EvidenceRecord; incidentId: string };

export default function VerificationPage() {
  const [snapshot, setSnapshot] = useState<EvidenceSnapshot | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    loadEvidenceSnapshot()
      .then((result) => { if (active) { setSnapshot(result); setState("ready"); } })
      .catch((cause) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : "Unexpected SOC API error");
          setState("error");
        }
      });
    return () => { active = false; };
  }, []);

  const rows = useMemo<VerificationRow[]>(() => {
    if (!snapshot) return [];
    return snapshot.details.flatMap((detail) => detail.records
      .filter((record) => record.record_type === "sandbox_verdict")
      .map((record) => ({ record, incidentId: detail.incident.incident_id }))
    );
  }, [snapshot]);

  const counts = useMemo(() => ({
    exploit: rows.filter(({ record }) => detailText(record, "verdict") === "PASS_EXPLOIT").length,
    noExploit: rows.filter(({ record }) => detailText(record, "verdict") === "NO_EXPLOIT").length,
    unresolved: rows.filter(({ record }) => !["PASS_EXPLOIT", "NO_EXPLOIT"].includes(detailText(record, "verdict"))).length,
    bytes: rows.reduce((total, row) => total + (numberValue(row.record, "transferred_bytes") || 0), 0)
  }), [rows]);

  return (
    <main className="app-shell">
      <Sidebar active="verification" state={state} />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> VERIFICATION LAB</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "VERDICTS LOADED" : state === "error" ? "API UNAVAILABLE" : "LOADING VERDICTS"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">DETERMINISTIC VERIFICATION</div><h1>Verification lab</h1><p>Inspectable sandbox outcomes, execution metadata and evidence references.</p></div>
            <div className="heading-meta">NO REMOTE EXECUTION · NO MUTATION</div>
          </div>
          {state === "loading" && <div className="panel empty-state"><span className="spinner" />Loading verification records…</div>}
          {state === "error" && <div className="panel empty-state error-state"><strong>Could not load verification records</strong><span>{error}</span></div>}
          {state === "ready" && <>
            <section className="analysis-notice">
              <strong>Stored verification evidence · not a live execution console</strong>
              <span>This page displays verifier records already stored by the SOC API; it never starts Docker, strace or Foundry jobs. The current public Render store starts empty. Local test-fixture verdicts are labelled in CI evidence and must not be interpreted as live executions.</span>
            </section>
            <div className="metric-grid">
              <Metric label="VERDICT RECORDS" value={rows.length} hint="Linked to stored incidents" />
              <Metric label="PASS EXPLOIT" value={counts.exploit} hint="Stored PASS_EXPLOIT verdicts" tone="danger" />
              <Metric label="NO EXPLOIT" value={counts.noExploit} hint="Stored NO_EXPLOIT verdicts" tone="safe" />
              <Metric label="UNRESOLVED" value={counts.unresolved} hint="Timeout, harness error or inconclusive" tone="review" />
            </div>
            <section className="panel incident-panel">
              <div className="panel-header"><div><div className="eyebrow">SANDBOX EVIDENCE</div><h2>Verification records <span className="count-chip">{rows.length}</span></h2></div></div>
              {rows.length === 0 ? <div className="empty-state"><strong>No verification records available</strong><span>The current incident set contains no sandbox verdict records.</span></div> : (
                <div className="incident-table-wrap">
                  <table className="incident-table">
                    <thead><tr><th>SCENARIO</th><th>VERDICT</th><th>HARNESS</th><th>TIME</th><th>TRANSFER</th><th>EVIDENCE</th></tr></thead>
                    <tbody>{rows.map(({ record, incidentId }) => {
                      const verdict = detailText(record, "verdict");
                      const connections = arrayValue(record, "successful_connections");
                      const attempted = arrayValue(record, "attempted_connections");
                      return <tr key={record.record_id}>
                        <td><Link className="incident-id" href={"/incidents/" + encodeURIComponent(incidentId)}>{record.scenario_id}</Link><small className="table-sub">{dateTime(record.timestamp)}</small></td>
                        <td><span className={"status-pill " + verdictClass(verdict)}>{verdict.replaceAll("_", " ")}</span></td>
                        <td><strong>{detailText(record, "sandbox_type")}</strong><small className="table-sub">{detailText(record, "harness_version")}</small></td>
                        <td><span className="number-cell">{detailText(record, "execution_ms")} ms</span><small className="table-sub">Exit: {detailText(record, "exit_code")}</small></td>
                        <td><span className="number-cell">{detailText(record, "transferred_bytes")} B</span><small className="table-sub">{connections.length} successful · {attempted.length} attempted</small></td>
                        <td><small className="table-sub">{record.evidence_refs.map((ref) => shortId(ref, 24)).join(" · ") || "No evidence refs"}</small><Link className="open-link" href={"/incidents/" + encodeURIComponent(incidentId)}>DETAIL ↗</Link></td>
                      </tr>;
                    })}</tbody>
                  </table>
                </div>
              )}
              <div className="panel-foot"><span>FIXTURE-REPORTED TRANSFER TOTAL: {counts.bytes} BYTES</span><span>DO NOT INTERPRET AS REAL NETWORK ACTIVITY</span></div>
            </section>
          </>}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>READ-ONLY · STORED VERIFIER OUTPUTS</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value, hint, tone = "" }: { label: string; value: number; hint: string; tone?: string }) {
  return <div className={"metric-card " + (tone ? "metric-" + tone : "")}><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div><div className="metric-hint">{hint}</div></div>;
}
