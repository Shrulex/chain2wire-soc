"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { detailText, loadEvidenceSnapshot, loadFlowDriftObservations, numberValue, type EvidenceSnapshot } from "@/lib/load-evidence";
import { dateTime } from "@/lib/format";
import type { EvidenceRecord } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";
type FlowTelemetryRow = { record: EvidenceRecord; incidentId: string };
type DriftTelemetryRow = { record: EvidenceRecord; incidentId?: string };

export default function TelemetryPage() {
  const [snapshot, setSnapshot] = useState<EvidenceSnapshot | null>(null);
  const [driftRecords, setDriftRecords] = useState<EvidenceRecord[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([loadEvidenceSnapshot(), loadFlowDriftObservations()])
      .then(([result, drift]) => {
        if (active) {
          setSnapshot(result);
          setDriftRecords(drift);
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

  const flowRows = useMemo<FlowTelemetryRow[]>(() => {
    if (!snapshot) return [];
    return snapshot.details.flatMap((detail) => detail.records
      .filter((record) => record.record_type === "flow_alert")
      .map((record) => ({ record, incidentId: detail.incident.incident_id }))
    );
  }, [snapshot]);

  const driftRows = useMemo<DriftTelemetryRow[]>(() => {
    return driftRecords.map((record) => {
      const incident = snapshot?.incidents.find((item) =>
        (item.drift_observation_ids || []).includes(record.record_id)
      );
      return { record, incidentId: incident?.incident_id };
    });
  }, [driftRecords, snapshot]);

  const versions = Array.from(new Set(flowRows.map(({ record }) => detailText(record, "model_version")).filter((value) => value !== "—")));
  const adapted = flowRows.filter(({ record }) => detailText(record, "tta_adapted") === "true").length;

  return (
    <main className="app-shell">
      <Sidebar active="telemetry" state={state} />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> MODEL TELEMETRY</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "FLOW CONTEXT LOADED" : state === "error" ? "API UNAVAILABLE" : "LOADING TELEMETRY"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">ENCRYPTED-FLOW CONTEXT</div><h1>Model telemetry</h1><p>Payload-free flow metadata, anomaly context and drift observations.</p></div>
            <div className="heading-meta">CONTEXT ONLY · NOT A MALICIOUSNESS LABEL</div>
          </div>
          {state === "loading" && <div className="panel empty-state"><span className="spinner" />Loading flow telemetry…</div>}
          {state === "error" && <div className="panel empty-state error-state"><strong>Could not load flow telemetry</strong><span>{error}</span></div>}
          {state === "ready" && <>
            <section className="analysis-notice">
              <strong>Checkpoint status: no trained flow model is loaded in this hosted demo.</strong>
              <span>Displayed flow-alert values are synthetic fixture metadata. The anomaly score is not a probability and cannot establish malicious activity. Drift observations describe distribution change only; they never independently escalate or dismiss an incident.</span>
            </section>
            <div className="metric-grid">
              <Metric label="FLOW ALERTS" value={flowRows.length} hint="Associated with synthetic incidents" />
              <Metric label="DRIFT OBSERVATIONS" value={driftRows.length} hint="Separate informational context" />
              <Metric label="MODEL VERSIONS" value={versions.length} hint="Versions referenced by flow records" />
              <Metric label="TTA ADAPTED" value={adapted} hint="Records marked as adapted" />
            </div>
            <section className="panel incident-panel">
              <div className="panel-header"><div><div className="eyebrow">FLOW SUMMARY</div><h2>Encrypted-flow observations <span className="count-chip">{flowRows.length}</span></h2></div></div>
              {flowRows.length === 0 ? <div className="empty-state"><strong>No flow alerts available</strong><span>There are no flow-alert records in the current incident set.</span></div> : (
                <div className="incident-table-wrap">
                  <table className="incident-table">
                    <thead><tr><th>SCENARIO</th><th>APPLICATION</th><th>DESTINATION</th><th>ANOMALY SCORE*</th><th>DRIFT P-VALUE</th><th>MODEL</th><th>TTA</th></tr></thead>
                    <tbody>{flowRows.map(({ record, incidentId }) => (
                      <tr key={record.record_id}>
                        <td><Link className="incident-id" href={"/incidents/" + encodeURIComponent(incidentId)}>{record.scenario_id}</Link><small className="table-sub">{dateTime(record.timestamp)}</small></td>
                        <td><strong>{detailText(record, "application_protocol").toUpperCase()}</strong><small className="table-sub">{detailText(record, "transport_protocol").toUpperCase()}</small></td>
                        <td><span className="number-cell">{detailText(record, "destination_ip")}:{detailText(record, "destination_port")}</span></td>
                        <td><span className="number-cell">{numberValue(record, "anomaly_score")?.toFixed(3) || "—"}</span></td>
                        <td><span className="number-cell">{numberValue(record, "ks_drift_pvalue")?.toExponential(2) || "—"}</span></td>
                        <td><small>{detailText(record, "model_version")}</small></td>
                        <td>{detailText(record, "tta_adapted")}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
              <div className="panel-foot"><span>*SYNTHETIC FIXTURE SCORES IN THIS DEPLOYMENT</span><span>NO PAYLOAD CONTENT IS DISPLAYED</span></div>
            </section>
            <section className="panel incident-panel">
              <div className="panel-header"><div><div className="eyebrow">DRIFT MONITOR</div><h2>Distribution-shift observations <span className="count-chip">{driftRows.length}</span></h2></div></div>
              {driftRows.length === 0 ? <div className="empty-state compact-empty"><strong>No flow-drift observations are stored in the current demo.</strong><span>Drift-only records are listed through a separate bounded GET feed and do not need to belong to an incident.</span></div> : (
                <div className="incident-table-wrap">
                  <table className="incident-table">
                    <thead><tr><th>SCENARIO</th><th>DETECTOR</th><th>WINDOW</th><th>DRIFT FEATURES</th><th>ALPHA</th><th>DATASET</th><th>INTERPRETATION</th></tr></thead>
                    <tbody>{driftRows.map(({ record, incidentId }) => (
                      <tr key={record.record_id}>
                        <td>{incidentId ? <Link className="incident-id" href={"/incidents/" + encodeURIComponent(incidentId)}>{record.scenario_id}</Link> : <span className="incident-id">{record.scenario_id}</span>}<small className="table-sub">{dateTime(record.timestamp)}</small></td>
                        <td>{detailText(record, "detector")}</td>
                        <td><span className="number-cell">{detailText(record, "sample_count")}</span><small className="table-sub">{detailText(record, "window_id")}</small></td>
                        <td>{detailText(record, "drift_features")}</td>
                        <td>{detailText(record, "per_feature_alpha")}</td>
                        <td>{detailText(record, "dataset_id")}</td>
                        <td>{detailText(record, "interpretation")}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
            </section>
          </>}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>READ-ONLY · PAYLOAD-FREE FLOW CONTEXT</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value, hint }: { label: string; value: number; hint: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div><div className="metric-hint">{hint}</div></div>;
}
