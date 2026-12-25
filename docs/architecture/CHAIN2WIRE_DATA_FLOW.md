# Chain2Wire-SOC architecture and data-flow diagrams

**Diagram provenance:** originally reconciled at `2c3306ff45a23d5cc01751be6aba9859e92fcaa9` (main, 2026-12-24; PR #284). PR #296 adds the Kustomize LIVE deployment overlay and schema validation; the diagrams describe logical flow and trust boundaries, not a production topology guarantee. The final release tag and exact main SHA are canonical for the current code. Confirm service names and environment settings against the Compose/Kustomize manifests before changing infrastructure.

## 1. Logical event and evidence flow

```mermaid
flowchart LR
  subgraph Sources["Telemetry and evidence sources"]
    CI["CI / build / repository events"]
    Host["Host and security telemetry"]
    Net["Zeek / network telemetry"]
    Sim["Inert DEMO scenario generator"]
  end
  CI --> Adapters["Source adapters"]
  Host --> Adapters
  Net --> Adapters
  Sim --> Adapters
  Adapters --> Broker["Redpanda event transport"]
  Broker --> Worker["Ingestion / normalization worker"]
  Worker --> Schema["Typed event envelope / OCSF-ECS-oriented fields"]
  Schema --> Store["PostgreSQL event, incident and evidence metadata"]
  Schema --> Objects["S3-compatible raw evidence objects"]
  Store --> Correlator["Idempotency, correlation and provenance association"]
  Objects --> Correlator
  Correlator --> ICJ["Investigator – Challenger – Judge triage"]
  ICJ --> API["FastAPI read API / protected LIVE API"]
  Store --> API
  Objects --> API
  API --> Dashboard["Dashboard / analyst review"]
  Correlator --> Graph["Provenance and context graph"]
  Graph --> API
  Verifier["Deterministic sandbox verification"] --> Correlator
  Verifier --> Objects
```

**Interpretation:** Redpanda carries event envelopes; PostgreSQL stores operational records and object storage retains raw evidence. Correlation links records using explicit identifiers and bounded contextual joins. A context association (for example, endpoint/time proximity) is not automatically a causal provenance edge. Deterministic verification contributes execution evidence but must not be treated as independent ground truth when the evaluation label is derived from that same execution.

## 2. DEMO and LIVE trust boundaries

```mermaid
flowchart TB
  subgraph Demo["SOC_MODE=demo — isolated, resettable lab"]
    DGen["Synthetic / inert scenarios"]
    DBroker["DEMO Redpanda / topics / ACL"]
    DWorker["DEMO worker"]
    DDB["DEMO PostgreSQL / fixed-tenant RLS"]
    DObj["DEMO object bucket prefix"]
    DAPI["DEMO API"]
    DUI["DEMO dashboard"]
    DGen --> DBroker --> DWorker
    DWorker --> DDB
    DWorker --> DObj
    DDB --> DAPI
    DObj --> DAPI
    DAPI --> DUI
  end
  subgraph Live["SOC_MODE=live — authorised telemetry only"]
    LSource["Authorised telemetry adapters"]
    LBroker["LIVE Redpanda / TLS / ACL"]
    LWorker["LIVE worker"]
    LDB["LIVE PostgreSQL / tenant RLS"]
    LObj["LIVE object storage"]
    LAPI["JWT-protected LIVE API"]
    LUI["LIVE dashboard"]
    LSource --> LBroker --> LWorker
    LWorker --> LDB
    LWorker --> LObj
    LDB --> LAPI
    LObj --> LAPI
    LAPI --> LUI
  end
  Operator["Operator / analyst identity"] -->|OIDC-issued JWT| LAPI
  Dev["Local developer"] -->|loopback-only demo credentials| DAPI
  DAPI -. "No shared DB, broker, bucket or credentials" .- LAPI
```

**Isolation requirements:** DEMO and LIVE use distinct credentials, persistence, broker authorization and object-storage prefixes. DEMO is synthetic and resettable. LIVE accepts only authorised telemetry. The public Render showcase is synthetic and read-only; it is not the LIVE data plane.

## 3. Evidence, triage and provenance lifecycle

```mermaid
sequenceDiagram
  participant S as Source adapter
  participant B as Redpanda
  participant W as Worker
  participant P as PostgreSQL
  participant O as Object storage
  participant C as Correlator / provenance graph
  participant V as Deterministic verifier
  participant J as ICJ triage
  participant A as API / dashboard
  S->>B: Typed event + stable event ID
  B->>W: At-least-once delivery
  W->>P: Idempotent event/incident write
  W->>O: Raw evidence object
  O-->>W: Object key + SHA-256
  W->>P: Persist evidence reference/hash
  P->>C: Event and evidence metadata
  O->>C: Evidence bytes/reference
  V->>O: Verification output and raw logs
  V->>C: Verification verdict + execution evidence
  C->>J: Correlated evidence + explicit link types
  J->>P: Triage result / uncertainty / review state
  P->>A: Read model
  O->>A: Evidence retrieval by authorised reference
  A-->>S: Analyst-facing incident/evidence view
```

**Delivery semantics:** the tested broker/worker pipeline is at-least-once with idempotent persistence, not a claim of end-to-end exactly-once delivery. Evidence hashes establish byte integrity, not correctness of the source labels. Human/independent adjudication remains necessary for research ground truth.

## 4. Backup and recovery flow

```mermaid
flowchart LR
  DB["LIVE PostgreSQL"] --> Dump["Consistent database export"]
  Dump --> Encrypt["age encryption"]
  Key["Operator-controlled recovery identity"] --> Encrypt
  Encrypt --> Check["SHA-256 manifest"]
  Check --> Target["Separate-volume / separately administered remote target"]
  Target --> Restore["Isolated restore environment"]
  Key --> Restore
  Restore --> Verify["Integrity, schema, tenant and application verification"]
  Verify --> RTO["Record RPO / RTO and recovery evidence"]
```

**Current evidence boundary:** CI verifies encrypted backup publication against an S3-compatible emulator and cross-runner artifact restoration. That is not proof of a durable operator-controlled remote target, independent key custody, multi-host fault tolerance or host-loss RPO/RTO. The target and key ownership shown above are required operational controls, not a claim that external infrastructure has been provisioned.

## 5. Research/model evaluation path

```mermaid
flowchart TD
  Raw["Licensed public dataset + source hash + label audit"]
  Split["Group / time / profile-disjoint split"]
  Train["Train-only feature fitting and model training"]
  Val["Independent validation: calibration and threshold selection"]
  Freeze["Freeze model, preprocessing and threshold"]
  Test["Untouched independent test / domain-shift cohort"]
  Metrics["FPR, recall, precision, PR-AUC, confusion matrix, group-bootstrap intervals"]
  Ablation["Feature/provenance/verifier ablations"]
  Raw --> Split --> Train --> Val --> Freeze --> Test --> Metrics
  Freeze --> Ablation
  Test --> Ablation
```

No threshold, feature, prompt or model choice may be tuned against the final test cohort. The current GraphSAGE transfer failure, ICJ class collapse, TTA non-improvement and limited verifier sample remain negative/unfinished findings until a separately versioned evaluation demonstrates otherwise.
