"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import Sidebar from "@/components/Sidebar";

type LoadState = "checking" | "ready" | "offline";
type ImportResult = {
  source_name: string;
  detected_format: string;
  records_seen: number;
  accepted: number;
  inserted: number;
  duplicates: number;
  conflicts: number;
  published_now: number;
  pending_outbox: number;
  delivery_status: "published" | "pending" | "not_configured";
  record_errors: Array<{ record_number: number; message: string }>;
  errors_truncated: boolean;
};

const FORMATS = [
  ["auto", "Auto-detect"],
  ["json", "JSON document"],
  ["jsonl", "JSON Lines (JSONL)"],
  ["ocsf-json", "OCSF JSON"],
  ["gelf-json", "GELF JSON"],
  ["csv", "CSV"],
  ["tsv", "TSV"],
  ["zeek-jsonl", "Zeek JSONL"],
  ["zeek-tsv", "Zeek TSV"],
  ["cef", "Common Event Format (CEF)"],
  ["syslog-rfc5424", "Syslog RFC 5424"],
  ["xml", "Windows Event / generic XML"],
  ["pcap", "PCAP / PCAPNG (flow metadata)"]
];

export default function IngestPage() {
  const [state, setState] = useState<LoadState>("checking");
  const [availableFormats, setAvailableFormats] = useState<string[]>([]);
  const [serviceError, setServiceError] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [format, setFormat] = useState("auto");
  const [sourceName, setSourceName] = useState("");
  const [scenarioId, setScenarioId] = useState("");
  const [mapping, setMapping] = useState("{}");
  const [mappingOpen, setMappingOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<ImportResult | null>(null);

  async function checkFormats() {
    setState("checking");
    setServiceError("");
    try {
      const response = await fetch("/api/ingest/formats", { cache: "no-store" });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.detail || "Ingestion service is unavailable.");
      }
      setAvailableFormats(Array.isArray(payload.formats) ? payload.formats : []);
      setState("ready");
    } catch (cause) {
      setState("offline");
      setServiceError(cause instanceof Error ? cause.message : "Could not reach the local ingestion API.");
    }
  }

  useEffect(() => {
    void checkFormats();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResult(null);
    if (!file) {
      setError("Choose a telemetry file first.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("The selected file exceeds the 10 MiB limit.");
      return;
    }
    let parsedMapping: unknown;
    try {
      parsedMapping = JSON.parse(mapping || "{}");
      if (!parsedMapping || typeof parsedMapping !== "object" || Array.isArray(parsedMapping)) {
        throw new Error("Field mapping must be a JSON object.");
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Field mapping must be valid JSON.");
      return;
    }

    setBusy(true);
    try {
      const headers = new Headers({
        "content-type": "application/octet-stream",
        "x-source-format": format,
        "x-source-name": sourceName.trim() || file.name
      });
      if (Object.keys(parsedMapping as Record<string, unknown>).length) {
        headers.set("x-field-mapping", JSON.stringify(parsedMapping));
      }
      if (scenarioId.trim()) {
        headers.set("x-scenario-id", scenarioId.trim());
      }
      const response = await fetch("/api/ingest", { method: "POST", headers, body: file });
      const payload = await response.json();
      const hasRowResults = Array.isArray(payload.record_errors) && typeof payload.records_seen === "number";
      if (!response.ok && response.status !== 207 && !(response.status === 422 && hasRowResults)) {
        throw new Error(payload.detail || "Telemetry import failed.");
      }
      setResult(payload as ImportResult);
      if (response.status === 422 && hasRowResults) {
        setError("No rows were accepted. The file was parsed, but every row failed validation. Review the rejected rows below.");
      } else if (response.status === 207) {
        setError("Import completed with record-level errors. Accepted rows are preserved; review the rejected rows below.");
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected ingestion error.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <Sidebar active="ingest" state={state === "ready" ? "ready" : state === "offline" ? "error" : "loading"} subtitle="Local import · server-side credentials" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> IMPORT TELEMETRY</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "offline" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "INGESTION API READY" : state === "offline" ? "LOCAL INGESTION OFFLINE" : "CHECKING INGESTION API"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">EXTERNAL SECURITY TELEMETRY</div>
              <h1>Import telemetry</h1>
              <p>Normalize source records into bounded, payload-minimized SOC context.</p>
            </div>
            <div className="heading-meta">CONTEXT ONLY · NO AUTO-INCIDENT CREATION</div>
          </div>

          <section className="analysis-notice">
            <strong>Local ingestion only. The hosted Render workspace intentionally disables uploads.</strong>
            <span>Files are sent to the local ingestion API through a same-origin server route. API credentials remain server-side and are never returned to the browser. Raw source lines are not stored by the normalizer, but hostnames, IP addresses, user names and command-line fields may still be sensitive.</span>
          </section>

          {state === "checking" && <div className="panel empty-state"><span className="spinner" />Checking the local ingestion service…</div>}
          {state === "offline" && (
            <div className="panel empty-state error-state">
              <strong>Telemetry import is unavailable</strong>
              <span>{serviceError}</span>
              <span>Start the local ingestion service (port 8001). Do not expose it to the public internet.</span>
              <button className="secondary-button" onClick={() => void checkFormats()}>Retry connection</button>
            </div>
          )}

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">INPUT ADAPTER</div><h2>Choose a source file</h2></div>
              <span className="count-chip">MAX 10 MiB</span>
            </div>
            <form className="ingest-form" onSubmit={submit}>
              <label className="field-label" htmlFor="telemetry-file">Telemetry file</label>
              <input
                id="telemetry-file"
                className="file-input"
                type="file"
                accept=".json,.jsonl,.ndjson,.csv,.tsv,.log,.txt,.cef,.xml,.pcap,.pcapng,.gz"
                onChange={(event) => {
                  setFile(event.target.files?.[0] || null);
                  setResult(null);
                  setError("");
                  if (!sourceName.trim()) setSourceName(event.target.files?.[0]?.name || "");
                }}
              />
              <p className="field-help">Supported inputs: JSON/JSONL, OCSF JSON, GELF JSON, CSV/TSV, Zeek JSONL/TSV, CEF, RFC5424 syslog, Windows Event/generic XML and payload-free PCAP/PCAPNG IPv4/IPv6 flow summaries. PCAP payloads are never stored. Binary EVTX, ZIP/tar or nested archives, and non-IP protocol decoding are not supported. A single gzip (.gz) wrapper is supported when the uncompressed content is within the 10 MiB cap.</p>

              <div className="form-grid">
                <div>
                  <label className="field-label" htmlFor="source-format">Input format</label>
                  <select id="source-format" className="filter-select full-width" value={format} onChange={(event) => setFormat(event.target.value)}>
                    {FORMATS.filter(([value]) => availableFormats.includes(value)).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="field-label" htmlFor="source-name">Source label</label>
                  <input id="source-name" className="search-input full-width" value={sourceName} onChange={(event) => setSourceName(event.target.value)} maxLength={256} placeholder="e.g. firewall-east-2026-12-11.jsonl" />
                </div>
              </div>

              <div className="form-grid">
                <div>
                  <label className="field-label" htmlFor="scenario-id">Investigation scope ID (optional)</label>
                  <input
                    id="scenario-id"
                    className="search-input full-width"
                    value={scenarioId}
                    onChange={(event) => setScenarioId(event.target.value)}
                    maxLength={128}
                    placeholder="e.g. incident-2026-0417"
                  />
                  <p className="field-help">Scopes imported records into an existing investigation. It does not create a provenance edge by itself.</p>
                </div>
              </div>

              <div className="mapping-block">
                <button type="button" className="secondary-button" onClick={() => setMappingOpen((value) => !value)} aria-expanded={mappingOpen}>
                  {mappingOpen ? "Hide custom field mapping" : "Configure custom field mapping"}
                </button>
                {mappingOpen && (
                  <div className="mapping-editor">
                    <label className="field-label" htmlFor="field-mapping">Canonical field to source path (JSON)</label>
                    <textarea
                      id="field-mapping"
                      className="mapping-textarea"
                      value={mapping}
                      onChange={(event) => setMapping(event.target.value)}
                      spellCheck={false}
                      rows={7}
                    />
                    <p className="field-help">Example: {"{"}"src_ip": "client.address", "dst_ip": "server.address", "user_name": "principal.name"{"}"}. Only canonical field names are accepted. Nested JSON paths are supported.</p>
                  </div>
                )}
              </div>

              <div className="ingest-actions">
                <button className="primary-button" type="submit" disabled={busy || !file || state !== "ready"}>
                  {busy ? "IMPORTING…" : "IMPORT & NORMALIZE"}
                </button>
                <span className="field-help">Invalid rows are reported individually. Accepted rows in the same upload are retained.</span>
              </div>
            </form>
          </section>

          {error && <section className="panel ingest-feedback" role="alert"><strong>{error}</strong></section>}
          {result && (
            <section className="panel incident-panel" aria-live="polite">
              <div className="panel-header"><div><div className="eyebrow">INGESTION RESULT</div><h2>{result.source_name}</h2></div><span className="count-chip">{result.detected_format.toUpperCase()}</span></div>
              <div className="metric-grid">
                <Metric label="RECORDS SEEN" value={result.records_seen} />
                <Metric label="INSERTED" value={result.inserted} />
                <Metric label="DUPLICATES" value={result.duplicates} />
                <Metric label="ROW ERRORS" value={result.record_errors.length} />
                <Metric label="IDENTITY CONFLICTS" value={result.conflicts} />
              </div>
              <div className="result-line"><span>Outbox published now: <strong>{result.published_now}</strong></span><span>Pending: <strong>{result.pending_outbox}</strong></span><span>Delivery: <strong>{result.delivery_status}</strong></span></div>
              {result.record_errors.length > 0 && (
                <div className="error-list">
                  <h3>Rows requiring review</h3>
                  <ul>{result.record_errors.map((item, index) => <li key={index}>Record {item.record_number}: {item.message}</li>)}</ul>
                  {result.errors_truncated && <p className="field-help">Additional errors were omitted from this response to keep the result bounded.</p>}
                </div>
              )}
              <p className="field-help">Imported telemetry is available in <Link href="/telemetry" className="incident-id">Telemetry records</Link>. It remains context and does not create incidents on its own.</p>
            </section>
          )}

          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>LOCAL ONLY · BOUNDED UTF-8 IMPORT</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value.toString().padStart(2, "0")}</div></div>;
}
