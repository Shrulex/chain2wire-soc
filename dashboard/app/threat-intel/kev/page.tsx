"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import Sidebar from "@/components/Sidebar";

type KevEntry = {
  cve_id: string;
  vendor_project: string;
  product: string;
  vulnerability_name: string;
  date_added: string;
  short_description: string;
  required_action: string;
  due_date: string;
  ransomware_campaign: "Known" | "Unknown";
  forensic_triage: "Yes" | "No" | null;
  notes: string;
  cwes: string[];
};

type CatalogStatus = {
  imported: boolean;
  catalog_version: string | null;
  date_released: string | null;
  entry_count: number;
  sha256: string | null;
  source_url: string | null;
  catalog_url: string | null;
  fetched_at: string | null;
};

type LoadState = "loading" | "ready" | "error";

function dateText(value: string | null | undefined): string {
  if (!value) return "Not available";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString();
}

export default function KevThreatIntelPage() {
  const [entries, setEntries] = useState<KevEntry[]>([]);
  const [catalog, setCatalog] = useState<CatalogStatus | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [query, setQuery] = useState("");
  const [ransomware, setRansomware] = useState("all");
  const [appliedQuery, setAppliedQuery] = useState("");
  const [error, setError] = useState("");

  async function load(search = appliedQuery, campaign = ransomware) {
    setState("loading");
    setError("");
    const params = new URLSearchParams({ limit: "100" });
    if (search.trim()) params.set("q", search.trim());
    if (campaign !== "all") params.set("ransomware_campaign", campaign);
    try {
      const response = await fetch("/api/threat-intel/kev?" + params.toString(), {
        cache: "no-store"
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "CISA KEV service is unavailable.");
      setCatalog(payload.catalog || null);
      setEntries(Array.isArray(payload.entries) ? payload.entries : []);
      setState("ready");
    } catch (cause) {
      setState("error");
      setError(cause instanceof Error ? cause.message : "Could not load the local CISA KEV snapshot.");
    }
  }

  useEffect(() => {
    void load("", "all");
  }, []);

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAppliedQuery(query);
    void load(query, ransomware);
  }

  function changeCampaign(value: string) {
    setRansomware(value);
    void load(appliedQuery, value);
  }

  return (
    <main className="app-shell">
      <Sidebar active="intel" state={state === "error" ? "error" : state === "loading" ? "loading" : "ready"} subtitle="CISA KEV · context only" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> THREAT INTELLIGENCE</div>
          <div className="topbar-right">
            <span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} />
            {state === "ready" ? "LOCAL CATALOG READY" : state === "error" ? "INTELLIGENCE API OFFLINE" : "LOADING CATALOG"}
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">PUBLIC VULNERABILITY INTELLIGENCE</div>
              <h1>CISA Known Exploited Vulnerabilities</h1>
              <p>Search CISA’s published list of vulnerabilities known to have been exploited in the wild.</p>
            </div>
            <div className="heading-meta">NO API KEY · CC0 CATALOG DATA</div>
          </div>

          <section className="analysis-notice">
            <strong>Reference context only — not an incident verdict.</strong>
            <span>A CVE appearing in KEV does not prove that your software inventory contains the affected product, that a vulnerable version is deployed, or that an asset has been compromised. Confirm product/version applicability and vendor guidance before taking action. KEV is a vulnerability catalog, not an IOC feed or attack-traffic dataset.</span>
          </section>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">IMPORTED SNAPSHOT</div><h2>Catalog status</h2></div>
              <button className="secondary-button" onClick={() => void load()} disabled={state === "loading"}>REFRESH LOOKUP</button>
            </div>
            {catalog?.imported ? (
              <>
              <div className="metric-grid">
                <div className="metric-card"><span className="eyebrow">CATALOG VERSION</span><strong>{catalog.catalog_version}</strong><small>{catalog.entry_count.toLocaleString()} entries</small></div>
                <div className="metric-card"><span className="eyebrow">CISA RELEASED</span><strong>{dateText(catalog.date_released)}</strong><small>Source publication time</small></div>
                <div className="metric-card"><span className="eyebrow">LAST FETCHED</span><strong>{dateText(catalog.fetched_at)}</strong><small>Local synchronization time</small></div>
              </div>
              <div className="field-help">
                Source: <a href={catalog.catalog_url || "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"} target="_blank" rel="noreferrer">CISA KEV catalog</a>
                {" · "}Retrieved from: {catalog.source_url || "not recorded"}
              </div>
              </>
            ) : (
              <div className="empty-state">
                {state === "loading" ? "Loading catalog state…" : "No CISA KEV snapshot has been imported into this SOC database yet."}
                {state !== "loading" && <span>On the local SOC host, run <code>python -m services.soc.sync_kev</code> to fetch and validate the current public feed. This command requires outbound HTTPS but no API key.</span>}
              </div>
            )}
          </section>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">BOUNDED LOCAL SEARCH</div><h2>Vulnerability catalog <span className="count-chip">{entries.length}</span></h2></div>
              <span className="field-help">Showing up to 100 entries</span>
            </div>
            <form className="ingest-form" onSubmit={submitSearch}>
              <label className="field-label" htmlFor="kev-query">Search CVE, vendor, product or description</label>
              <div className="table-actions">
                <input id="kev-query" className="search-input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="e.g. CVE-2026-1234, Microsoft, TeamCity…" maxLength={128} />
                <select className="filter-select" value={ransomware} onChange={(event) => changeCampaign(event.target.value)} aria-label="Filter by known ransomware campaign use">
                  <option value="all">All ransomware status</option>
                  <option value="Known">Known ransomware use</option>
                  <option value="Unknown">Unknown ransomware use</option>
                </select>
                <button className="primary-button" type="submit" disabled={state === "loading"}>SEARCH</button>
              </div>
            </form>

            {state === "loading" && <div className="empty-state">Loading vulnerability records…</div>}
            {state === "error" && <div className="empty-state error-state"><strong>Could not load the KEV snapshot</strong><span>{error}</span><button className="secondary-button" onClick={() => void load()}>RETRY</button></div>}
            {state === "ready" && catalog?.imported && entries.length === 0 && (
              <div className="empty-state"><strong>No matching vulnerabilities</strong><span>Try a different CVE, vendor, product or ransomware filter.</span></div>
            )}
            {state === "ready" && catalog?.imported && entries.length > 0 && (
              <div className="incident-list">
                {entries.map((entry) => (
                  <article className="incident-row" key={entry.cve_id}>
                    <div className="incident-main">
                      <strong><a className="incident-id" href={"https://nvd.nist.gov/vuln/detail/" + encodeURIComponent(entry.cve_id)} target="_blank" rel="noreferrer">{entry.cve_id}</a> · {entry.vulnerability_name}</strong>
                      <span className="incident-meta">{entry.vendor_project} · {entry.product}</span>
                      <span className="field-help">{entry.short_description}</span>
                      <span className="field-help"><strong>Required action:</strong> {entry.required_action}</span>
                      <span className="field-help">Added {entry.date_added} · Due {entry.due_date} · Ransomware use: {entry.ransomware_campaign} · Forensic triage: {entry.forensic_triage || "Not specified"}</span>
                      <span className="field-help">CWEs: {entry.cwes.join(", ") || "Not listed"}</span>
                    </div>
                    <div className="table-actions"><span className="count-chip">KEV CONTEXT</span></div>
                  </article>
                ))}
              </div>
            )}
            {state === "ready" && catalog?.imported && (
              <div className="panel-foot">
                <span>RESULTS {entries.length} · SORTED BY DATE ADDED</span>
                <span>SHA-256 {catalog.sha256?.slice(0, 16) || "—"}…</span>
              </div>
            )}
          </section>

          <footer className="page-footer">
            <span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span>
            <span>DATA SOURCE: CISA KEV · NO AUTOMATED RESPONSE</span>
          </footer>
        </div>
      </section>
    </main>
  );
}
