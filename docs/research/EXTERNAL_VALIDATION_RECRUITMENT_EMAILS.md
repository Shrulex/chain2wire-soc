# Track B external validation — recruitment email templates

Replace bracketed placeholders with accurate details. Do not claim ethics approval, institutional sponsorship, compensation, access rights or a publication commitment unless actually confirmed. Keep private contact details out of the public repository.

## R1 — independent lineage reviewer

**Subject:** Request for independent review of SynthChain event-lineage evidence

Hello [Name],

I am completing a research project on cross-layer security telemetry provenance and am seeking an independent technical reviewer for a bounded event-lineage validation task.

The task is to inspect a separately prepared, hash-bound sample of SynthChain v4 step-event to raw-record links. The packet includes proposed unique links, ambiguous candidates and unresolved cases. The review is limited to whether the cited raw source member/line is an exact and unique match; it does not ask you to evaluate detector predictions or infer benign/malicious labels.

To preserve independence, reviewers receive separate files and must not see model outputs or each other's decisions. The estimated workload is approximately 300 review rows. The protocol, source archive hash, decision definitions and submission instructions will be provided before you decide whether to participate.

I am looking for someone who did not develop the matching method and can declare relevant conflicts. Would you be willing to review the packet, or recommend an appropriate independent reviewer?

There is no expectation to endorse the research hypothesis. Negative, ambiguous and unresolved findings are equally valid.

Thank you,
[Your name]
[Project / institution, if applicable]
[Contact]

## R1 — publisher or dataset custodian

**Subject:** Request to clarify SynthChain v4 timestamp semantics and event crosswalk

Hello [Publisher/Custodian],

I am conducting a reproducibility study using the public SynthChain v4 artifact [record/DOI]. The repository has preserved the archive SHA-256 and a conservative event-lineage audit. A separate UTC-normalized sensitivity analysis produces substantially more candidate links, so I do not want to treat the UTC interpretation as ground truth without your confirmation.

Could you clarify, preferably in writing:

1. Are timezone-naive timestamps in the published step-event exports intended to represent UTC?
2. Does that rule apply consistently to each telemetry source, or are source-specific timezone/offset rules used?
3. What timestamp precision and serialization/truncation rules should be applied when matching step-event rows to raw telemetry?
4. Is there an authoritative source-file/record-line crosswalk, especially for Suricata EVE records and the currently unresolved rows?
5. Can you confirm the version/identity of the archive and whether the public artifact's documented labels and source references have the intended semantics described in the paper?

I will cite your response and preserve it as provenance evidence. I will not interpret silence or an ambiguous answer as confirmation.

Thank you,
[Your name]
[Project / institution, if applicable]
[Contact]

## R2 — independent execution-group contributor

**Subject:** Request for independently sourced security execution cases for research evaluation

Hello [Name],

I am preparing an independent evaluation of a deterministic security verifier. I am seeking genuinely distinct malicious and benign execution cases with source-level provenance and independently supportable labels.

A qualifying group is a distinct source case and mechanism with its own source reference, licence/use permission, source SHA-256, execution-manifest SHA-256 and label evidence. Repeated runs, seeds, retries or parameter variations of the same fixture do not count as separate groups. The confirmatory test requires at least 10 independent malicious and 10 independent benign groups; 20+ per class is preferred.

Labels must be supported independently of the verifier's own output or features. Two reviewers will label cases while blinded to model/verifier predictions; a third independent adjudicator will resolve disagreements. The dataset will be used only within the stated licence and permission terms, and private data will not be committed to the public repository.

Would you be able to contribute suitable cases or point me to a dataset/custodian that can? I can send the frozen inclusion criteria and evidence schema before any transfer.

Thank you,
[Your name]
[Project / institution, if applicable]
[Contact]

## R2 — independent blinded reviewer

**Subject:** Invitation to independently label blinded security execution cases

Hello [Name],

I am seeking an independent reviewer for a research evaluation of security execution evidence. You would receive a private case packet with source/evidence references and a frozen protocol. Please independently label each case as malicious, benign or unknown based only on the supplied non-verifier evidence.

You will not receive model scores, verifier outputs, provenance-match results or the other reviewer's decisions. A second reviewer will work independently using a separate file. A distinct third adjudicator will resolve disagreements. The test cohort is not scored unless it contains at least 10 genuinely independent groups in each binary class and passes the custodian's provenance and rights checks.

Please let me know if you are willing to participate and can declare that you did not develop the verifier being evaluated, along with any relevant conflicts of interest.

Thank you,
[Your name]
[Project / institution, if applicable]
[Contact]
