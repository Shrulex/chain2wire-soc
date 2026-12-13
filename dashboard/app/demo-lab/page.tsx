"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Sidebar from "@/components/Sidebar";

type AttackTag = {
  id: string;
  name: string;
  tactic: string;
  url: string;
};

type DemoScenario = {
  key: string;
  title: string;
  description: string;
  attack_tags: AttackTag[];
  execution: string;
};

type DemoEvent = {
  sequence: number;
  stage: string;
  status: string;
  payload: Record<string, unknown>;
  created_at: string;
};

type DemoRun = {
  run_id: string;
  scenario_id: string;
  scenario: string;
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED" | "RESET";
  result: Record<string, unknown>;
  events: DemoEvent[];
};

type LoadState = "locked" | "loading" | "ready" | "error";

const stageLabels: Record<string, string> = {
  simulator: "Scenario simulator",
  broker: "Redpanda broker",
  ingestion: "Schema validation & ingestion",
  provenance: "Provenance graph",
  investigate_challenge_judge: "Investigate · Challenge · Judge",
  soar_dry_run: "SOAR dry-run response",
  quarantine: "Quarantine",
};

export default function DemoLabPage() {
  const [token, setToken] = useState("");
  const [state, setState] = useState<LoadState>("locked");
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [activeScenario, setActiveScenario] = useState("unsigned-container-deployment");
  const [run, setRun] = useState<DemoRun | null>(null);
  const [loadingScenario, setLoadingScenario] = useState("");
  const [resetting, setResetting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const authorizedFetch = useCallback((url: string, init: RequestInit = {}) => {
    return fetch(url, {
      ...init,
      headers: {
        ...(init.headers || {}),
        Authorization: "Bearer " + token,
      },
      cache: "no-store",
    });
  }, [token]);

  async function unlock() {
    setState("loading");
    setError("");
    setNotice("");
    try {
      const response = await authorizedFetch("/api/demo/scenarios");
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not connect to interactive DEMO.");
      if (body.mode !== "demo" || body.tenant_id !== "DEMO") {
        throw new Error("Backend mode/tenant mismatch; DEMO data was not loaded.");
      }
      setScenarios(Array.isArray(body.scenarios) ? body.scenarios : []);
      setState("ready");
    } catch (cause) {
      setScenarios([]);
      setState("error");
      setError(cause instanceof Error ? cause.message : "Unexpected DEMO API error.");
    }
  }

  const refreshRun = useCallback(async (runId: string) => {
    const response = await authorizedFetch("/api/demo/runs/" + encodeURIComponent(runId));
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || "Could not refresh DEMO run.");
    if (body.mode !== "demo" || body.tenant_id !== "DEMO") {
      throw new Error("Backend returned a non-DEMO run.");
    }
    setRun(body.run as DemoRun);
  }, [authorizedFetch]);

  useEffect(() => {
    if (!run || !["QUEUED", "RUNNING"].includes(run.status) || state !== "ready") return;
    const timer = window.setInterval(() => {
      void refreshRun(run.run_id).catch((cause) => {
        setError(cause instanceof Error ? cause.message : "Could not refresh DEMO run.");
      });
    }, 1500);
    return () => window.clearInterval(timer);
  }, [run, state, refreshRun]);

  async function triggerScenario(key: string) {
    setLoadingScenario(key);
    setError("");
    setNotice("");
    setRun(null);
    try {
      const response = await authorizedFetch(
        "/api/demo/scenarios/" + encodeURIComponent(key) + "/run",
        { method: "POST" },
      );
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail?.message || body.detail || "Could not start DEMO scenario.");
      if (body.mode !== "demo" || body.tenant_id !== "DEMO" || body.soar?.execution_performed !== false) {
        throw new Error("DEMO run failed tenant or dry-run safety verification.");
      }
      setNotice("Scenario published to the DEMO Redpanda topic. Worker events will appear below.");
      await refreshRun(body.run_id);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected scenario trigger error.");
    } finally {
      setLoadingScenario("");
    }
  }

  async function resetDemo() {
    if (!window.confirm("Reset only the DEMO tenant? This clears DEMO records, incidents, runs and DEMO object versions. LIVE data is not touched.")) return;
    setResetting(true);
    setError("");
    setNotice("");
    try {
      const response = await authorizedFetch("/api/demo/reset", { method: "POST" });
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.detail?.message || body.detail || "DEMO reset failed.");
      }
      setRun(null);
      setNotice(
        "DEMO reset complete. Deleted "
        + body.records_deleted + " records, "
        + body.incidents_deleted + " incidents and "
        + body.objects_deleted + " object versions. New DEMO epoch: "
        + body.new_epoch + ".",
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unexpected DEMO reset error.");
    } finally {
      setResetting(false);
    }
  }

  function lock() {
    setToken("");
    setScenarios([]);
    setRun(null);
    setError("");
    setNotice("");
    setState("locked");
  }

  const active = scenarios.find((item) => item.key === activeScenario) || null;
  const counts = useMemo(() => {
    const events = run?.events || [];
    return {
      ingested: events.filter((item) => item.stage === "ingestion" && item.status === "COMPLETED").length,
      provenance: events.filter((item) => item.stage === "provenance").length,
      decisions: events.filter((item) => item.stage === "investigate_challenge_judge").length,
    };
  }, [run]);

  return (
    <main className="app-shell">
      <Sidebar
        active="demo-lab"
        state={state === "error" ? "error" : state === "loading" ? "loading" : "ready"}
        subtitle="Interactive DEMO tenant · synthetic inert records"
      />
      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">WORKSPACE <span>/</span> INTERACTIVE EXAMINER DEMO</div>
          <div className="topbar-right">
            <span className={state === "ready" ? "live-indicator" : state === "error" ? "error-indicator" : "waiting-indicator"} />
            {state === "ready" ? "DEMO PIPELINE READY" : state === "error" ? "DEMO API UNAVAILABLE" : "DEMO ACCESS LOCKED"}
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">SOC_MODE=DEMO · TENANT=DEMO</div>
              <h1>Interactive attack simulator</h1>
              <p>Publish controlled, inert attack scenarios into the isolated DEMO stream and inspect the shared SOC engine as it processes them.</p>
            </div>
            <div className="table-actions">
              {state === "ready" && <button className="secondary-button" onClick={() => void resetDemo()} disabled={resetting}>{resetting ? "RESETTING…" : "RESET DEMO STATE"}</button>}
              {state === "ready" && <button className="secondary-button" onClick={lock}>LOCK DEMO VIEW</button>}
            </div>
          </div>

          <section className="analysis-notice">
            <strong>Safe examiner simulation only.</strong>
            <span>Events are synthetic and typed. No payload, package hook, binary, exploit, container or external network request is executed. ATT&amp;CK tags are scenario mappings, not a claim that a detector independently discovered the technique. SOAR output is always DRY_RUN.</span>
          </section>

          {state !== "ready" && (
            <section className="panel mini-panel">
              <div className="eyebrow">EXAMINER ACCESS</div>
              <h3>Unlock interactive DEMO</h3>
              <p className="policy-line">Enter the separate DEMO dashboard token. It stays in page memory and is sent only to same-origin server routes; backend Kafka and object-store credentials remain server-side.</p>
              <div className="table-actions" style={{ justifyContent: "flex-start", marginTop: 14 }}>
                <input
                  className="search-input"
                  type="password"
                  value={token}
                  onChange={(event) => setToken(event.target.value)}
                  onKeyDown={(event) => { if (event.key === "Enter" && token.length >= 32) void unlock(); }}
                  placeholder="DEMO dashboard access token"
                  autoComplete="off"
                  spellCheck={false}
                  aria-label="DEMO dashboard access token"
                />
                <button className="secondary-button" onClick={() => void unlock()} disabled={token.length < 32 || state === "loading"}>
                  {state === "loading" ? "CONNECTING…" : "UNLOCK DEMO"}
                </button>
              </div>
              {state === "error" && <div className="empty-state error-state"><strong>Could not unlock DEMO</strong><span>{error}</span></div>}
              {state === "locked" && <div className="muted-text" style={{ marginTop: 12 }}>No DEMO records are requested until the examiner unlocks this view.</div>}
            </section>
          )}

          {state === "ready" && (
            <>
              {error && <div className="empty-state error-state"><strong>DEMO operation failed</strong><span>{error}</span></div>}
              {notice && <div className="analysis-notice"><strong>Pipeline update</strong><span>{notice}</span></div>}
              <section className="panel incident-panel">
                <div className="panel-header">
                  <div><div className="eyebrow">ON-DEMAND SCENARIOS</div><h2>Choose an attack simulation <span className="count-chip">{scenarios.length}</span></h2></div>
                  <span className="heading-meta">REAL BROKER · SYNTHETIC INPUTS</span>
                </div>
                <div className="demo-scenario-grid">
                  {scenarios.map((scenario) => (
                    <button
                      key={scenario.key}
                      type="button"
                      className={activeScenario === scenario.key ? "demo-scenario-card selected" : "demo-scenario-card"}
                      onClick={() => setActiveScenario(scenario.key)}
                      disabled={Boolean(loadingScenario)}
                    >
                      <span className="eyebrow">{scenario.key.replaceAll("-", " ")}</span>
                      <strong>{scenario.title}</strong>
                      <span>{scenario.description}</span>
                      <small>{scenario.attack_tags.map((tag) => tag.id).join(" · ")}</small>
                    </button>
                  ))}
                </div>
                {active && (
                  <div className="panel-foot">
                    <span>SELECTED: {active.title}</span>
                    <button
                      className="primary-button"
                      onClick={() => void triggerScenario(active.key)}
                      disabled={Boolean(loadingScenario)}
                    >
                      {loadingScenario === active.key ? "PUBLISHING…" : "TRIGGER END-TO-END SCENARIO"}
                    </button>
                    <span>NO HOST EXECUTION · NO LIVE WEBHOOKS</span>
                  </div>
                )}
              </section>

              {run && (
                <>
                  <div className="metric-grid">
                    <Metric label="RUN STATUS" value={run.status} />
                    <Metric label="RECORDS INGESTED" value={counts.ingested.toString()} />
                    <Metric label="PROVENANCE STAGES" value={counts.provenance.toString()} />
                    <Metric label="I-C-J DECISIONS" value={counts.decisions.toString()} />
                  </div>

                  <div className="bottom-grid">
                    <section className="panel mini-panel">
                      <div className="eyebrow">MAPPED MITRE ATT&amp;CK</div>
                      <h3>{active?.title || run.scenario}</h3>
                      <div className="attack-tag-list">
                        {(active?.attack_tags || []).map((tag) => (
                          <div className="attack-tag" key={tag.id}>
                            <a href={tag.url} target="_blank" rel="noreferrer">{tag.id} · {tag.name}</a>
                            <small>{tag.tactic}</small>
                          </div>
                        ))}
                      </div>
                      <p className="policy-line">These techniques describe the scenario being simulated. They are not presented as model-inferred ground truth.</p>
                    </section>
                    <section className="panel mini-panel">
                      <div className="eyebrow">GUARDED RESPONSE</div>
                      <h3>SOAR: DRY_RUN</h3>
                      <p className="policy-line">Proposed evidence collection and operator notification only. No isolation, blocking, token revocation or external webhook is executed.</p>
                      <div className="status-pill status-review">EXECUTION DISABLED</div>
                    </section>
                  </div>

                  <section className="panel incident-panel">
                    <div className="panel-header">
                      <div><div className="eyebrow">BROKER / WORKER EVENT FEED</div><h2>Pipeline activity <span className="count-chip">{run.events?.length || 0}</span></h2></div>
                      <span className="heading-meta">{run.status} · {run.run_id.slice(0, 8)}</span>
                    </div>
                    {!run.events?.length ? (
                      <div className="empty-state"><span className="spinner" />Waiting for the DEMO worker to consume the published records…</div>
                    ) : (
                      <div className="demo-event-list">
                        {run.events.map((event) => (
                          <article className="demo-event" key={event.sequence}>
                            <span className="demo-event-sequence">#{event.sequence}</span>
                            <div className="demo-event-main">
                              <strong>{stageLabels[event.stage] || event.stage}</strong>
                              <small>{new Date(event.created_at).toLocaleTimeString()} · {event.status}</small>
                              <pre>{JSON.stringify(event.payload, null, 2)}</pre>
                            </div>
                            <span className={event.status === "FAILED" ? "status-pill status-danger" : "status-pill status-review"}>{event.status}</span>
                          </article>
                        ))}
                      </div>
                    )}
                    <div className="panel-foot"><span>RUN {run.run_id}</span><span>MODE DEMO · TENANT DEMO</span><span>NO LIVE DATA PATH</span></div>
                  </section>
                </>
              )}
            </>
          )}
          <footer className="page-footer"><span>CHAIN2WIRE-SOC · INTERACTIVE DEMO</span><span>SEPARATE DEMO POSTGRES / S3 / KAFKA</span></footer>
        </div>
      </section>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card metric-neutral">
      <div className="metric-label">{label}</div>
      <div className="metric-value demo-metric-text">{value}</div>
      <div className="metric-hint">DEMO run telemetry</div>
    </div>
  );
}
