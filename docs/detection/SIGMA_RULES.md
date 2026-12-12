# Sigma-compatible detection rules

Chain2Wire-SOC includes a deliberately constrained Sigma YAML subset evaluator. It is not a full Sigma processing pipeline and does not claim compatibility with every SigmaHQ rule.

## Supported syntax

- Windows log source product, with security, application and system services.
- Selection mappings with AND across fields, OR across list values, and OR across alternative mappings.
- Basic condition expressions: selection names, and, or, not, parentheses, N of selection_* and all of selection_*.
- Modifiers: contains, startswith, endswith, exists, all, cased and cidr.
- Case-insensitive string matching by default.
- Windows Event XML aliases including EventID, Computer, TargetUserName, SubjectUserName, ProcessId, Image, CommandLine and IpAddress.

Unknown products, modifiers and condition syntax are rejected at import. The evaluator does not implement regular expressions, timeframes, temporal correlation, aggregation, count thresholds, pipelines, correlation rules, backend-specific processing, wildcard field names or arbitrary Sigma transformations.

## Safety and limits

- Rule YAML is loaded using PyYAML SafeLoader. Duplicate keys, Python object tags and recursive aliases are rejected.
- Rule size is limited to 16 KiB; YAML trees are limited to 2,000 nodes and 12 levels.
- A rule may contain at most 20 selections, 10 alternative mappings per selection, 80 fields per selection and 32 values per field.
- At most 50 rules may be enabled. Rule versions are identified by SHA-256 content digests.
- Matches are persisted idempotently by event ID, rule ID and rule version.
- Import or activation replays at most the latest 5,000 stored normalized security telemetry events.
- Rules run only after telemetry has been normalized and accepted into the event store.
- A match is context only. It is stored locally and, when a publisher is configured, enters the durable outbox for the dedicated security.sigma.matches topic. It is not an independent maliciousness verdict and never triggers a response or blocks a host.
- The ingestion API derives sigma_rule_match records internally from a validated stored security_telemetry event and a pinned rule version/SHA-256. The public raw IngestionEvent union does not accept client-supplied Sigma match records.
- The derived record contains the exact source_event_id, rule ID/version/digest, matched selections, and rule-authored ATT&CK tags. The SOC relay validates the typed record and stores it as sigma_rule_match; correlation links it to a source telemetry record only by exact event ID. Scenario ID and timestamp do not create this link.
- The SOC read API exposes GET /api/v1/telemetry/sigma-matches (SOC read credential required). The Rules dashboard shows local matches separately from records observed in the downstream SOC store. A local match is not reported as relayed until it is present in the SOC store.

## Operator workflow

1. Open Detection rules in the dashboard.
2. Upload a YAML rule. The API validates only the documented subset and rejects unsupported features.
3. Enable or disable the rule. Re-enabling replays the bounded telemetry history; old matches remain versioned.
4. Review local matches together with source and event metadata. In a connected full-lab deployment, check the separate Forwarded rule matches panel to confirm that the derived record reached the SOC relay/store; pending_outbox is an ingestion-outbox count, not proof of delivery.

The hosted Render demo is read-only and does not expose rule uploads or mutations. A Sigma-only case can be correlated for analyst review, but the Investigator/Challenger/Judge policy must return NEEDS_HUMAN; Sigma alone cannot auto-escalate, auto-dismiss, or trigger a response. SARIF exports the match as a note with contextOnly=true and independentMaliciousnessVerdict=false. The source telemetry event and rule definition still need analyst review and independent corroboration.

## MITRE ATT&CK rule-tag references

Sigma rule matches preserve the original rule tags and additionally expose a constrained ATT&CK context object:
- recognized Enterprise tactic tags are surfaced as rule-authored tactic labels;
- tags matching attack.t#### or attack.t####.### are surfaced as technique references with links to the corresponding MITRE ATT&CK technique page;
- duplicate tags are deduplicated in the derived context; unknown attack.* and non-ATT&CK tags remain in the original Sigma tags and are not re-labelled as tactics or techniques.

The dashboard labels these as ATT&CK references supplied by the rule author. The event itself is not independently classified into a technique, and a match does not prove that an adversary performed the behavior. An imported rule can be incorrect, stale, over-broad or mis-tagged; analysts must review the rule text and underlying event evidence.

References:
- Sigma rule-tag conventions: https://github.com/SigmaHQ/sigma-specification
- MITRE ATT&CK technique catalog: https://attack.mitre.org/techniques/
- Example technique reference: https://attack.mitre.org/techniques/T1059/001/
