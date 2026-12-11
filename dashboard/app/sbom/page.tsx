"use client";

import Link from "next/link";
import { useState, type ChangeEvent } from "react";
import Sidebar from "@/components/Sidebar";

type Vulnerability = {
  id: string;
  aliases: string[];
  summary: string;
  details?: string;
  modified?: string | null;
  references: string[];
  cisa_kev?: {
    cve_id: string;
    vendor_project: string;
    product: string;
    date_added: string;
    due_date: string;
    required_action: string;
  } | null;
};

type MaliciousPackageIntel = {
  available: boolean;
  matched: boolean;
  status: string;
  note: string;
  package_name?: string;
  source_repo?: string | null;
  source_commit?: string | null;
};

type PackageResult = {
  package: { name: string; version: string; ecosystem: string; purl?: string | null; source_ref?: string | null };
  vulnerabilities: Vulnerability[];
  malicious_package_intel?: MaliciousPackageIntel;
  openssf_malicious_package_intel?: OpenSSFPackageIntel;
};

type MaliciousPackageCatalog = {
  imported: boolean;
  source_repo: string | null;
  source_commit: string | null;
  npm_sha256: string | null;
  pypi_sha256: string | null;
  npm_entry_count: number;
  pypi_entry_count: number;
  fetched_at: string | null;
};

type OpenSSFReportReference = {
  report_id: string;
  summary: string;
  source_path: string;
  source_sha256: string;
  references: string[];
};

type OpenSSFPackageIntel = {
  available: boolean;
  matched: boolean;
  status: string;
  note: string;
  source_repo?: string | null;
  source_commit?: string | null;
  dataset_id?: string | null;
  registry_provenance?: string;
  analyst_review_required?: boolean;
  reports?: OpenSSFReportReference[];
  reports_truncated?: boolean;
};

type OpenSSFCatalog = {
  imported: boolean;
  dataset_id: string | null;
  source_repo: string | null;
  source_commit: string | null;
  source_license: string | null;
  curated_records_sha256: string | null;
  source_hash_manifest_sha256: string | null;
  report_count: number;
  package_version_count: number;
  fetched_at: string | null;
};

type SbomReport = {
  format: string;
  document_sha256: string;
  component_count: number;
  package_count: number;
  warnings: string[];
  warnings_truncated: boolean;
  external_lookup: string;
  source?: string;
  vulnerability_count: number;
  kev_match_count: number;
  kev_catalog_checked: boolean;
  malicious_package_catalog: MaliciousPackageCatalog;
  malicious_package_catalog_checked: boolean;
  malicious_package_match_count: number;
  openssf_malicious_package_catalog: OpenSSFCatalog;
  openssf_malicious_package_catalog_checked: boolean;
  openssf_malicious_package_match_count: number;
  all_source_malicious_package_match_count: number;
  packages: PackageResult[];
  context_only: boolean;
  persistence: string;
};

export default function SbomAssessmentPage() {
  const [file, setFile] = useState<File | null>(null);
  const [lookup, setLookup] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<SbomReport | null>(null);

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.target.files?.[0] || null);
    setReport(null);
    setError("");
  }

  async function analyze() {
    if (!file) {
      setError("Choose a CycloneDX or SPDX JSON SBOM first.");
      return;
    }
    setBusy(true);
    setError("");
    setReport(null);
    try {
      const response = await fetch("/api/sbom/analyze", {
        method: "POST",
        headers: {
          "content-type": "application/octet-stream",
          "x-sbom-format": "auto",
          "x-allow-external-osv": lookup ? "true" : "false"
        },
        body: file
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "SBOM assessment failed.");
      setReport(payload as SbomReport);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected SBOM assessment error.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <Sidebar active="sbom" state={busy ? "loading" : error ? "error" : "ready"} subtitle="SBOM · OSV · CISA KEV" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> SBOM ASSESSMENT</div>
          <div className="topbar-right"><span className={busy ? "waiting-indicator" : "live-indicator"} /> {busy ? "ANALYZING INVENTORY" : "LOCAL ASSESSMENT READY"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">SOFTWARE SUPPLY-CHAIN VISIBILITY</div>
              <h1>SBOM vulnerability assessment</h1>
              <p>Inspect version-pinned software components against public vulnerability records.</p>
            </div>
            <div className="heading-meta">CYCLONEDX · SPDX · OSV · CISA KEV</div>
          </div>

          <section className="analysis-notice">
            <strong>Inventory privacy and decision boundary.</strong>
            <span>The uploaded SBOM is parsed in memory and is not stored. External OSV lookup is off by default. Turning it on discloses package ecosystem, name and version/PURL to OSV.dev. Results are context only: they do not prove a deployed asset is affected, create an incident, or trigger response. The hosted Render demo is read-only; use a locally configured SOC API for analysis.</span>
          </section>

          <section className="panel incident-panel">
            <div className="panel-header">
              <div><div className="eyebrow">LOCAL FILE IMPORT</div><h2>Inventory document</h2></div>
              <span className="field-help">Maximum 2 MiB · JSON only</span>
            </div>
            <div className="ingest-form">
              <label className="field-label" htmlFor="sbom-file">CycloneDX 1.4–1.6 or SPDX 2.2–2.3 JSON</label>
              <input id="sbom-file" type="file" accept=".json,application/json" onChange={chooseFile} />
              {file && <span className="field-help">Selected: {file.name} · {(file.size / 1024).toFixed(1)} KiB</span>}
              <label className="field-help" style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <input type="checkbox" checked={lookup} onChange={(event) => setLookup(event.target.checked)} />
                Send package names and versions to public OSV for version-aware vulnerability lookup
              </label>
              <div className="table-actions">
                <button className="primary-button" onClick={() => void analyze()} disabled={busy || !file}>
                  {busy ? "ANALYZING…" : lookup ? "ASSESS WITH OSV" : "PARSE LOCALLY"}
                </button>
                <span className="field-help">No API key required · no SBOM persistence</span>
              </div>
            </div>
            {error && <div className="empty-state error-state"><strong>Assessment failed</strong><span>{error}</span></div>}
          </section>

          {report && (
            <>
              <div className="metric-grid">
                <div className="metric-card"><span className="eyebrow">SCANNABLE PACKAGES</span><strong>{report.package_count}</strong><small>{report.component_count} extracted components</small></div>
                <div className="metric-card"><span className="eyebrow">VULNERABILITIES</span><strong>{report.vulnerability_count}</strong><small>{report.external_lookup === "osv_completed" ? "OSV version lookup completed" : "External lookup not requested"}</small></div>
                <div className="metric-card"><span className="eyebrow">CISA KEV MATCHES</span><strong>{report.kev_match_count}</strong><small>{report.kev_catalog_checked ? "Compared with local CISA snapshot" : "No local KEV snapshot checked"}</small></div>
                <div className="metric-card"><span className="eyebrow">DATADOG PACKAGE MATCHES</span><strong>{report.malicious_package_match_count}</strong><small>{report.malicious_package_catalog_checked ? "Pinned npm / PyPI manifest checked" : "Datadog manifest not imported"}</small></div>
                <div className="metric-card"><span className="eyebrow">OPENSSF EXACT-VERSION MATCHES</span><strong>{report.openssf_malicious_package_match_count}</strong><small>{report.openssf_malicious_package_catalog_checked ? "Pinned report corpus checked" : "OpenSSF corpus not imported"}</small></div>
              </div>
              <section className="analysis-notice">
                <strong>Local malicious-package manifest cross-check.</strong>
                <span>{report.malicious_package_catalog_checked
                  ? `Checked against ${report.malicious_package_catalog.source_repo} at commit ${report.malicious_package_catalog.source_commit}. This is positive threat-intelligence context only; entries absent from the manifest are inconclusive, not benign. Package archives were not fetched.`
                  : "No local Datadog package manifest has been imported. No external package lookup was performed for this cross-check."}</span>
              </section>
              <section className="analysis-notice">
                <strong>OpenSSF positive-only report corpus.</strong>
                <span>{report.openssf_malicious_package_catalog_checked
                  ? `Checked against ${report.openssf_malicious_package_catalog.source_repo} at commit ${report.openssf_malicious_package_catalog.source_commit}. The ${report.openssf_malicious_package_catalog.report_count.toLocaleString()} admitted reports cover ${report.openssf_malicious_package_catalog.package_version_count.toLocaleString()} exact package-version observations. Labels are upstream reports, not independently re-adjudicated ground truth. SBOM data does not prove public-registry origin; every match requires analyst review.`
                  : "No OpenSSF corpus has been imported into this local SOC database. No remote package corpus lookup is performed during SBOM analysis."}</span>
              </section>
              <section className="panel incident-panel">
                <div className="panel-header">
                  <div><div className="eyebrow">PACKAGE REVIEW</div><h2>Versioned components</h2></div>
                  <span className="count-chip">{report.package_count} packages</span>
                </div>
                {report.packages.map((item) => (
                  <article className="incident-row" key={item.package.ecosystem + ":" + item.package.name + "@" + item.package.version}>
                    <div className="incident-main">
                      <strong>{item.package.name} · {item.package.version}</strong>
                      <span className="incident-meta">{item.package.ecosystem} · {item.package.purl || "PURL unavailable"}</span>
                      {item.vulnerabilities.length === 0 && <span className="field-help">No OSV records returned for this exact package/version.</span>}
                      {item.malicious_package_intel && (
                        <div className="analysis-notice">
                          <strong>{item.malicious_package_intel.matched
                            ? item.malicious_package_intel.status === "compromised_version"
                              ? "SOURCE-LISTED COMPROMISED VERSION"
                              : "SOURCE-LISTED MALICIOUS-INTENT PACKAGE"
                            : item.malicious_package_intel.status.replaceAll("_", " ").toUpperCase()}</strong>
                          <span>{item.malicious_package_intel.note}</span>
                        </div>
                      )}
                      {item.openssf_malicious_package_intel && (
                        <div className="analysis-notice">
                          <strong>{item.openssf_malicious_package_intel.matched
                            ? "OPENSSF SOURCE-LISTED EXACT VERSION"
                            : item.openssf_malicious_package_intel.status.replaceAll("_", " ").toUpperCase()}</strong>
                          <span>{item.openssf_malicious_package_intel.note}</span>
                          {item.openssf_malicious_package_intel.reports?.map((report) => (
                            <div key={report.report_id}>
                              <strong>{report.report_id}</strong>
                              {report.summary ? <span>{report.summary}</span> : null}
                              <span className="field-help">Source report SHA-256: {report.source_sha256}</span>
                              {report.references.map((reference) => (
                                <a key={reference} href={reference} target="_blank" rel="noreferrer">{reference}</a>
                              ))}
                            </div>
                          ))}
                          {item.openssf_malicious_package_intel.reports_truncated && (
                            <span className="field-help">Additional upstream reports were omitted from this response.</span>
                          )}
                          {item.openssf_malicious_package_intel.matched && (
                            <span className="field-help">Verify lockfile resolved URL, registry scope, package integrity and build provenance. A matching package name/version alone does not prove which registry supplied it.</span>
                          )}
                        </div>
                      )}
                      {item.vulnerabilities.map((vulnerability) => (
                        <div key={vulnerability.id} className="analysis-notice">
                          <strong>{vulnerability.id}{vulnerability.aliases.length ? " · " + vulnerability.aliases.join(", ") : ""}</strong>
                          {vulnerability.id.toUpperCase().startsWith("MAL-") && (
                            <span className="field-help">
                              OSV malicious-package report. Verify the exact resolved package registry, lockfile integrity and build provenance; a same-name private/internal package is not confirmed by this match.
                            </span>
                          )}
                          <span>{vulnerability.summary || "No short summary provided by OSV."}</span>
                          {vulnerability.cisa_kev ? (
                            <span><strong>CISA KEV:</strong> {vulnerability.cisa_kev.cve_id} · {vulnerability.cisa_kev.vendor_project} / {vulnerability.cisa_kev.product}. Required action: {vulnerability.cisa_kev.required_action}</span>
                          ) : null}
                          {vulnerability.references.map((reference) => <a key={reference} href={reference} target="_blank" rel="noreferrer">{reference}</a>)}
                        </div>
                      ))}
                    </div>
                    <div className="table-actions"><span className="count-chip">{item.vulnerabilities.length} OSV records</span></div>
                  </article>
                ))}
              </section>
              {report.warnings.length > 0 && (
                <section className="panel incident-panel">
                  <div className="eyebrow">UNSCANNED COMPONENTS / INPUT WARNINGS</div>
                  {report.warnings.map((warning, index) => <div className="field-help" key={index}>{warning}</div>)}
                  {report.warnings_truncated && <div className="field-help">Additional warnings were truncated.</div>}
                </section>
              )}
              <section className="analysis-notice">
                <strong>Assessment provenance</strong>
                <span>Source format: {report.format} · SHA-256: {report.document_sha256} · Persistence: {report.persistence} · Context only: {String(report.context_only)}</span>
              </section>
            </>
          )}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>NO AUTOMATED RESPONSE · INVENTORY NOT STORED</span></footer>
        </div>
      </section>
    </main>
  );
}
