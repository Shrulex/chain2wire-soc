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
- A match is context only. It does not create an incident, modify the triage verdict, trigger a response, or block a host.

## Operator workflow

1. Open Detection rules in the dashboard.
2. Upload a YAML rule. The API validates only the documented subset and rejects unsupported features.
3. Enable or disable the rule. Re-enabling replays the bounded telemetry history; old matches remain versioned.
4. Review matches together with source and event metadata.

The hosted Render demo is read-only and does not expose rule uploads or mutations. A rule match is not a confirmed incident; analyst review and corroborating evidence remain required.
