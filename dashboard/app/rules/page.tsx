"use client";

import Link from "next/link";
import { useEffect, useState, type ChangeEvent } from "react";
import Sidebar from "@/components/Sidebar";

type Rule = {
  rule_id: string;
  title: string;
  level: string;
  status: string;
  tags: string[];
  sha256: string;
  version: number;
  enabled: boolean;
  created_at: string;
  updated_at: string;
};

type RuleMatch = {
  event_id: string;
  rule_id: string;
  rule_version: number;
  matched_at: string;
  match: {
    title?: string;
    level?: string;
    status?: string;
    matched_selections?: string[];
    attack_tactics?: string[];
    attack_techniques?: Array<{
      tag: string;
      technique_id: string;
      url: string;
      source: string;
    }>;
    attack_mapping_source?: string;
    attack_mapping_note?: string;
    source_name?: string | null;
    source_format?: string | null;
    timestamp?: string | null;
    category?: string | null;
    action?: string | null;
    severity?: number | null;
    host_name?: string | null;
    user_name?: string | null;
    evidence_refs?: string[];
  };
};

type TriagePolicy = {
  version: number;
  settings: {
    code_dismiss_score_max: number;
    flow_dismiss_score_max: number;
  };
  sha256: string;
  created_at: string;
};

type TriagePolicyHistoryEntry = TriagePolicy & { active: boolean };

type LoadState = "loading" | "ready" | "offline";

function dateText(value: string | null | undefined): string {
  if (!value) return "Source time unavailable";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString();
}

export default function RulesPage() {
  const [rules, setRules] = useState<Rule[]>([]);
  const [matches, setMatches] = useState<RuleMatch[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [busy, setBusy] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [triagePolicy, setTriagePolicy] = useState<TriagePolicy | null>(null);
  const [policyHistory, setPolicyHistory] = useState<TriagePolicyHistoryEntry[]>([]);
  const [codeDismissMax, setCodeDismissMax] = useState("0.5");
  const [flowDismissMax, setFlowDismissMax] = useState("0.5");
  const [policyBusy, setPolicyBusy] = useState(false);
  const [policyMessage, setPolicyMessage] = useState("");

  async function load() {
    setState("loading");
    setError("");
    try {
      const [ruleResponse, matchResponse, policyResponse, historyResponse] = await Promise.all([
        fetch("/api/rules", { cache: "no-store" }),
        fetch("/api/rules/matches?limit=200", { cache: "no-store" }),
        fetch("/api/policy/triage", { cache: "no-store" }),
        fetch("/api/policy/triage/history?limit=20", { cache: "no-store" })
      ]);
      const [rulePayload, matchPayload, policyPayload, historyPayload] = await Promise.all([
        ruleResponse.json(),
        matchResponse.json(),
        policyResponse.json(),
        historyResponse.json()
      ]);
      if (!ruleResponse.ok) throw new Error(rulePayload.detail || "Rule API is unavailable.");
      if (!matchResponse.ok) throw new Error(matchPayload.detail || "Rule match API is unavailable.");
      if (!policyResponse.ok) throw new Error(policyPayload.detail || "Triage policy API is unavailable.");
      if (!historyResponse.ok) throw new Error(historyPayload.detail || "Triage policy history is unavailable.");
      setRules(Array.isArray(rulePayload.rules) ? rulePayload.rules : []);
      setMatches(Array.isArray(matchPayload.matches) ? matchPayload.matches : []);
      const policy = policyPayload as TriagePolicy;
      setTriagePolicy(policy);
      setCodeDismissMax(String(policy.settings.code_dismiss_score_max));
      setFlowDismissMax(String(policy.settings.flow_dismiss_score_max));
      setPolicyHistory(Array.isArray(historyPayload) ? historyPayload : []);
      setState("ready");
    } catch (cause) {
      setState("offline");
      setError(cause instanceof Error ? cause.message : "Could not reach the local rule API.");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const next = event.target.files?.[0] || null;
    setFile(next);
    setMessage("");
    setError("");
  }

  async function importRule(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setError("");
    if (!file) {
      setError("Choose a Sigma YAML rule file first.");
      return;
    }
    if (file.size === 0 || file.size > 16 * 1024) {
      setError("Rule file must be between 1 byte and 16 KiB.");
      return;
    }

    setBusy(true);
    try {
      const response = await fetch("/api/rules", {
        method: "POST",
        headers: { "content-type": "application/yaml" },
        body: await file.text()
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Rule import failed.");
      const rule = payload.rule as Rule;
      setMessage(
        "Imported " + rule.title + " (version " + String(rule.version) + "). " +
        String(payload.records_scanned) + " stored telemetry records checked; " +
        String(payload.matches_created) + " new context matches."
      );
      setFile(null);
      const input = document.getElementById("sigma-rule-file") as HTMLInputElement | null;
      if (input) input.value = "";
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected rule import error.");
    } finally {
      setBusy(false);
    }
  }

  async function saveTriagePolicy() {
    setPolicyBusy(true);
    setPolicyMessage("");
    setError("");
    const codeValue = Number(codeDismissMax);
    const flowValue = Number(flowDismissMax);
    if (
      !Number.isFinite(codeValue) || !Number.isFinite(flowValue) ||
      codeValue < 0 || codeValue > 1 || flowValue < 0 || flowValue > 1
    ) {
      setError("Both dismissal thresholds must be finite numbers between 0 and 1.");
      setPolicyBusy(false);
      return;
    }
    try {
      const response = await fetch("/api/policy/triage", {
        method: "PUT",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          code_dismiss_score_max: codeValue,
          flow_dismiss_score_max: flowValue
        })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Triage policy update failed.");
      const policy = payload as TriagePolicy;
      setTriagePolicy(policy);
      setCodeDismissMax(String(policy.settings.code_dismiss_score_max));
      setFlowDismissMax(String(policy.settings.flow_dismiss_score_max));
      setPolicyMessage(
        "Activated triage policy v" + String(policy.version) +
        " · SHA-256 " + policy.sha256.slice(0, 16) + "…"
      );
      const historyResponse = await fetch("/api/policy/triage/history?limit=20", { cache: "no-store" });
      const historyPayload = await historyResponse.json();
      if (historyResponse.ok && Array.isArray(historyPayload)) {
        setPolicyHistory(historyPayload as TriagePolicyHistoryEntry[]);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected triage policy update error.");
    } finally {
      setPolicyBusy(false);
    }
  }

  async function toggleRule(rule: Rule) {
    setBusy(true);
    setMessage("");
    setError("");
    try {
      const response = await fetch("/api/rules/" + encodeURIComponent(rule.rule_id) + "/enabled", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ enabled: !rule.enabled })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not change rule status.");
      setMessage(
        (payload.rule.enabled ? "Enabled " : "Disabled ") + rule.title +
        ". " + String(payload.matches_created) + " new context matches from " +
        String(payload.records_scanned) + " stored records."
      );
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected rule update error.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <Sidebar active="rules" state={state === "offline" ? "error" : state === "loading" ? "loading" : "ready"} subtitle="Local rules · context only" />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb"><Link href="/">WORKSPACE</Link> <span>/</span> DETECTION RULES</div>
          <div className="topbar-right"><span className={state === "ready" ? "live-indicator" : state === "offline" ? "error-indicator" : "waiting-indicator"} /> {state === "ready" ? "RULE ENGINE READY" : state === "offline" ? "LOCAL RULE API OFFLINE" : "LOADING RULES"}</div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">CONFIGURABLE DETECTION</div>
              <h1>Detection rules</h1>
              <p>Import, version and evaluate a bounded Sigma YAML subset against normalized Windows security telemetry.</p>
            </div>
            <div className="heading-meta">MAX 50 ENABLED · CONTEXT ONLY</div>
          </div>

          <section className="analysis-notice">
            <strong>Rule matches are not incidents or proof of malicious activity.</strong>
            <span>The current evaluator supports a documented Sigma subset only. Unsupported modifiers or condition syntax are rejected. Matches never trigger automated response, host blocking or an incident verdict. The hosted Render workspace is read-only; run the local ingestion API to manage rules.</span>
          </section>

          {state === "loading" && <div className="panel empty-state"><span className="spinner" />Checking local rule service…</div>}
          {state === "offline" && (
            <div className="panel empty-state error-state">
              <strong>Rule management is unavailable</strong>
              <span>{error}</span>
              <span>Start the local ingestion API on port 8001. Rule management is intentionally disabled in the hosted read-only demo.</span>
              <button className="secondary-button" onClick={() => void load()}>RETRY CONNECTION</button>
            </div>
          )}

          {state === "ready" && <>
            <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">VERSIONED POLICY GOVERNANCE</div><h2>Deterministic triage thresholds</h2></div>
                <span className="count-chip">{triagePolicy ? "POLICY v" + String(triagePolicy.version) : "POLICY UNAVAILABLE"}</span>
              </div>
              <div className="analysis-notice">
                <strong>Only the automatic-dismissal score cutoffs are configurable.</strong>
                <span>Escalation still requires linked code-to-flow provenance and positive deterministic verification. Dismissal still requires linked NO_EXPLOIT verification, no orphan verdicts, no contradiction and no challenger objections, plus both detector scores below these cutoffs. Unknown or incomplete evidence still goes to human review. These score values are uncalibrated policy cutoffs, not probabilities or measured risk.</span>
              </div>
              <div className="metric-grid">
                <div className="ingest-form">
                  <label className="field-label" htmlFor="code-dismiss-max">Code score dismissal maximum</label>
                  <input id="code-dismiss-max" type="number" min="0" max="1" step="0.01" value={codeDismissMax} onChange={(event) => setCodeDismissMax(event.target.value)} disabled={policyBusy} />
                  <span className="field-help">Code alert score must be strictly lower than this value.</span>
                </div>
                <div className="ingest-form">
                  <label className="field-label" htmlFor="flow-dismiss-max">Encrypted-flow score dismissal maximum</label>
                  <input id="flow-dismiss-max" type="number" min="0" max="1" step="0.01" value={flowDismissMax} onChange={(event) => setFlowDismissMax(event.target.value)} disabled={policyBusy} />
                  <span className="field-help">Flow anomaly score must be strictly lower than this value.</span>
                </div>
              </div>
              <div className="table-actions">
                <button className="primary-button" onClick={() => void saveTriagePolicy()} disabled={policyBusy || !triagePolicy}>
                  {policyBusy ? "SAVING POLICY…" : "SAVE NEW POLICY VERSION"}
                </button>
                <span className="field-help">Default v1 preserves the original 0.5 / 0.5 cutoffs. An identical update does not create a new version.</span>
              </div>
              {triagePolicy && (
                <div className="field-help">
                  Active policy SHA-256: {triagePolicy.sha256} · Created: {dateText(triagePolicy.created_at)}
                </div>
              )}
              {policyMessage && <div className="empty-state" role="status">{policyMessage}</div>}
              <div className="panel-header">
                <div><div className="eyebrow">IMMUTABLE HISTORY</div><h3>Recent policy versions</h3></div>
                <span className="field-help">{policyHistory.length} versions</span>
              </div>
              {policyHistory.length === 0 ? (
                <div className="empty-state">No policy history available.</div>
              ) : (
                <div className="incident-list">
                  {policyHistory.map((item) => (
                    <article className="incident-row" key={item.version}>
                      <div className="incident-main">
                        <strong>Policy v{item.version} {item.active ? "· ACTIVE" : ""}</strong>
                        <span className="incident-meta">
                          Code max {item.settings.code_dismiss_score_max} · Flow max {item.settings.flow_dismiss_score_max}
                        </span>
                        <span className="field-help">SHA-256 {item.sha256} · {dateText(item.created_at)}</span>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>

            <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">RULE IMPORT</div><h2>Import Sigma YAML</h2></div>
                <span className="count-chip">MAX 16 KiB</span>
              </div>
              <form className="ingest-form" onSubmit={importRule}>
                <label className="field-label" htmlFor="sigma-rule-file">Rule file</label>
                <input id="sigma-rule-file" className="file-input" type="file" accept=".yml,.yaml,text/yaml,application/yaml" onChange={chooseFile} disabled={busy} />
                <p className="field-help">The API uses a safe YAML loader, rejects duplicate keys and object tags, and checks limits before storing the rule.</p>
                {file && <p className="field-help">Selected: {file.name} · {file.size.toLocaleString()} bytes</p>}
                <div className="ingest-actions">
                  <button className="primary-button" type="submit" disabled={busy || !file}>{busy ? "VALIDATING…" : "IMPORT RULE"}</button>
                  <Link href="/ingest" className="secondary-button">IMPORT TELEMETRY</Link>
                </div>
              </form>
            </section>

            {message && <section className="panel ingest-feedback" role="status"><strong>{message}</strong></section>}
            {error && <section className="panel ingest-feedback" role="alert"><strong>{error}</strong></section>}

            <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">VERSIONED REGISTRY</div><h2>Installed rules <span className="count-chip">{rules.length}</span></h2></div>
                <button className="secondary-button" onClick={() => void load()} disabled={busy}>REFRESH</button>
              </div>
              {rules.length === 0 ? <div className="empty-state">No rules are installed yet.</div> : (
                <div className="incident-list">
                  {rules.map((rule) => (
                    <article className="incident-row" key={rule.rule_id}>
                      <div className="incident-main">
                        <strong>{rule.title}</strong>
                        <span className="incident-meta">{rule.level.toUpperCase()} · {rule.status} · v{rule.version} · {rule.tags.join(", ") || "untagged"}</span>
                        <span className="field-help">ID {rule.rule_id} · SHA-256 {rule.sha256.slice(0, 16)}…</span>
                      </div>
                      <div className="table-actions">
                        <span className="count-chip">{rule.enabled ? "ENABLED" : "DISABLED"}</span>
                        <button className={rule.enabled ? "secondary-button" : "primary-button"} onClick={() => void toggleRule(rule)} disabled={busy}>
                          {rule.enabled ? "DISABLE" : "ENABLE"}
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>

            <section className="panel incident-panel">
              <div className="panel-header">
                <div><div className="eyebrow">EVIDENCE-BACKED CONTEXT</div><h2>Rule matches <span className="count-chip">{matches.length}</span></h2></div>
                <span className="field-help">Latest 200</span>
              </div>
              {matches.length === 0 ? <div className="empty-state">No imported telemetry has matched an enabled rule.</div> : (
                <div className="incident-list">
                  {matches.map((item) => (
                    <article className="incident-row" key={item.event_id + ":" + item.rule_id + ":" + String(item.rule_version)}>
                      <div className="incident-main">
                        <strong>{item.match.title || item.rule_id}</strong>
                        <span className="incident-meta">{(item.match.level || "unknown").toUpperCase()} · {item.match.category || "uncategorized"} · event {item.event_id}</span>
                        <span className="field-help">{item.match.source_name || "Unknown source"} · {item.match.source_format || "unknown format"} · rule v{item.rule_version}</span>
                        <span className="field-help">Host: {item.match.host_name || "unknown"} · User: {item.match.user_name || "unknown"} · Action: {item.match.action || "unknown"}</span>
                        <span className="field-help">Matched selections: {(item.match.matched_selections || []).join(", ") || "not reported"}</span>
                        {(item.match.attack_tactics?.length ?? 0) > 0 && (
                          <span className="field-help">ATT&CK tactic tags supplied by rule: {item.match.attack_tactics?.join(", ")}</span>
                        )}
                        {(item.match.attack_techniques?.length ?? 0) > 0 && (
                          <div className="field-help">
                            ATT&CK technique references supplied by rule:{" "}
                            {item.match.attack_techniques?.map((technique, index, all) => (
                              <span key={technique.technique_id}>
                                <a href={technique.url} target="_blank" rel="noreferrer">
                                  {technique.technique_id}
                                </a>
                                {index < all.length - 1 ? ", " : ""}
                              </span>
                            ))}
                          </div>
                        )}
                        {item.match.attack_mapping_note && (
                          <span className="field-help">{item.match.attack_mapping_note}</span>
                        )}
                        <span className="field-help">Source time: {dateText(item.match.timestamp)} · Match saved: {dateText(item.matched_at)}</span>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          </>}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · RESEARCH PROTOTYPE</span><span>SIGMA SUBSET · NO AUTOMATED RESPONSE</span></footer>
        </div>
      </section>
    </main>
  );
}
