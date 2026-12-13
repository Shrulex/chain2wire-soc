"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import Sidebar from "@/components/Sidebar";

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="panel incident-panel manual-section">
      <div className="panel-header"><div><div className="eyebrow">OPERATOR GUIDE</div><h2>{title}</h2></div></div>
      <div className="manual-section-body">{children}</div>
    </section>
  );
}

export default function ManualPage() {
  return (
    <main className="app-shell">
      <Sidebar active="manual" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> OPERATOR MANUAL</div>
          <div className="topbar-right"><span className="live-indicator" /> SERVICE GUIDE</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">HOW TO OPERATE THE SERVICE</div>
              <h1>Operator manual</h1>
              <p>Use the hosted demonstration safely, or run the real ingestion path in the local lab.</p>
            </div>
            <div className="heading-meta">HOSTED DEMO · LOCAL LAB</div>
          </div>

          <section className="analysis-notice">
            <strong>Important: the public dashboard is a read-only synthetic demonstration.</strong>
            <span>It shows seven seeded test incidents. It does not receive live telemetry, run detectors continuously, execute verification jobs or take response actions. Use the local ingestion/relay lab for controlled telemetry testing.</span>
          </section>

          <div className="metric-grid">
            <div className="panel mini-panel">
              <div className="eyebrow">HOSTED DASHBOARD</div>
              <h3>Inspect sample incidents</h3>
              <p>Use overview filters, incident details, provenance and stored verification examples.</p>
              <Link className="open-link" href="/">OPEN INCIDENT OVERVIEW ↗</Link>
            </div>
            <div className="panel mini-panel">
              <div className="eyebrow">LOCAL TESTING</div>
              <h3>Import authorised telemetry</h3>
              <p>Connect the dashboard to a loopback ingestion API or the full local broker relay lab.</p>
              <Link className="open-link" href="/ingest">OPEN TELEMETRY IMPORT ↗</Link>
            </div>
            <div className="panel mini-panel">
              <div className="eyebrow">COMPLETE INSTRUCTIONS</div>
              <h3>Setup and troubleshooting</h3>
              <p>Read the full manual for Windows/WSL commands, credentials, relay operation and backups.</p>
              <a className="open-link" href="https://github.com/Shrulex/chain2wire-soc/blob/main/docs/USER_OPERATOR_MANUAL.md" target="_blank" rel="noreferrer">OPEN FULL MANUAL ↗</a>
            </div>
          </div>

          <Section id="hosted-demo" title="1. Walk through the hosted demo">
            <ol className="manual-steps">
              <li>Open <Link href="/">Incident overview</Link> and inspect the seven sample incidents.</li>
              <li>Filter for <strong>ESCALATE_BLOCK</strong>, <strong>DISMISS_FP</strong> and <strong>NEEDS_HUMAN</strong>.</li>
              <li>Open an incident and inspect its linked code, flow and verifier records.</li>
              <li>Use <Link href="/provenance">Provenance graph</Link> to trace exact shared identifiers.</li>
              <li>Use <Link href="/verification">Verification lab</Link> to read stored test outcomes; it does not run a verifier.</li>
              <li>Use <Link href="/telemetry">Telemetry records</Link> to inspect the drift-only sample.</li>
            </ol>
            <p className="field-help">All hosted rows are synthetic. The word “BLOCK” in a disposition label does not mean a firewall or endpoint action was executed.</p>
            <a className="open-link" href="https://chain2wire-soc-api-y299.onrender.com/healthz" target="_blank" rel="noreferrer">CHECK HOSTED API HEALTH ↗</a>
          </Section>

          <Section id="hosted-limits" title="2. What is disabled on Render">
            <ul className="manual-steps">
              <li>Telemetry uploads, public event ingestion, record creation, incident correlation writes and triage mutations.</li>
              <li>Graph-analysis and static-candidate publishing services.</li>
              <li>Durable evidence storage: the hosted SQLite database is under /tmp and may be recreated after restart.</li>
            </ul>
            <p>Import telemetry is expected to show an unavailable/disabled response on the hosted service. Do not upload confidential or irreplaceable files here.</p>
            <p>The private <Link href="/code-candidates">Code candidates</Link> page asks for a dashboard operator token. An anonymous request is expected to be rejected; the hosted candidate inventory may be empty.</p>
          </Section>

          <Section id="local-lab" title="3. Use the local ingestion and relay lab">
            <p>The complete local data path is:</p>
            <pre className="manual-code">Telemetry file / typed event → Ingestion API → SQLite outbox → mTLS Redpanda → SOC relay → SOC API → Dashboard</pre>
            <ol className="manual-steps">
              <li>Prepare Python 3.11+, Node.js 24.22.1, Docker Compose and OpenSSL in a suitable local or free Linux/WSL environment.</li>
              <li>Copy .env.example to .env and generate separate random API tokens and SQLCipher keys. Never commit this file.</li>
              <li>Generate local broker certificates with bash scripts/generate_local_kafka_pki.sh.</li>
              <li>Start only redpanda, ingestion-api, soc-api and soc-relay using the full-lab Compose profile.</li>
              <li>Start the Next.js dashboard with its server-side SOC and ingestion API URLs/tokens configured.</li>
              <li>Import a small authorised test file from <Link href="/ingest">Import telemetry</Link>, then inspect the SOC telemetry feed and relay/outbox status.</li>
            </ol>
            <p>Telemetry is context, not an incident. The relay validates and stores source records; it does not by itself create code/flow alerts or triage decisions.</p>
            <a className="open-link" href="https://github.com/Shrulex/chain2wire-soc/blob/main/docs/USER_OPERATOR_MANUAL.md#5-full-local-ingestion-to-soc-relay-lab" target="_blank" rel="noreferrer">FULL LOCAL SETUP COMMANDS ↗</a>
          </Section>

          <Section id="security" title="4. Security rules">
            <ul className="manual-steps">
              <li>Keep local APIs bound to loopback. Never expose the writable SOC API or ingestion API directly to the public internet.</li>
              <li>Use separate ingestion, SOC-write, SOC-read and database-encryption secrets.</li>
              <li>Do not share API tokens, SQLCipher keys, broker private keys or source telemetry in screenshots, logs, Git commits or chat.</li>
              <li>Retain backups away from the live database and test restores. Never use Render’s ephemeral database as a backup.</li>
            </ul>
            <a className="open-link" href="https://github.com/Shrulex/chain2wire-soc/blob/main/docs/operations/SQLITE_BACKUP_RESTORE.md" target="_blank" rel="noreferrer">BACKUP AND RESTORE RUNBOOK ↗</a>
          </Section>

          <footer className="page-footer"><span>CHAIN2WIRE-SOC · OPERATOR GUIDE</span><span>READ THE MODE BOUNDARIES BEFORE IMPORTING DATA</span></footer>
        </div>
      </section>
    </main>
  );
}
