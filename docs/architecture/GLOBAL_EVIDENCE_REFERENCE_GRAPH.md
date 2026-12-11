# Global provenance reference graph

## Purpose

The provenance workspace includes a graph over all typed records in the SOC evidence store, not only records already attached to persisted incidents. It is an evidence-lineage view; it is not a graph anomaly detector and it does not create incidents.

## Graph model

The graph is bipartite:
- Record nodes represent typed evidence records from the SOC SQLite store.
- Reference nodes represent exact PR IDs, commit SHAs, build IDs, container IDs, or evidence references.
- Edges connect a record to a reference node only when that exact identifier/reference is present on the record.

Reference nodes are shared by all records carrying the same reference. This avoids generating a quadratic clique of record-to-record edges and shows the common identifier that supports the relationship.

Scenario ID, timestamp proximity, common host name, shared source/destination IP address and same event category are explicitly not edge bases. The graph does not infer attack paths or causal direction from these fields. An explicit shared commit/build/container identifier can still be ambiguous in a large repository or reused build environment; analysts must inspect the displayed record types, timestamps and source context before asserting causality.

## API

GET /api/v1/provenance/graph

Parameters:
- limit: 1–2,000 records (default 1,000);
- scenario_id: optional exact scenario ID filter;
- record_type: optional typed-record filter.

The response includes record/reference nodes, record-to-reference edges, shared-reference groups, counts, a truncated flag and explicit graph-policy flags. Filters are applied inside SQLite before the bounded newest-first record snapshot is read. The endpoint never modifies the evidence store.

## Limits

The graph only includes the bounded newest-first record window selected by limit. If truncated=true, older records exist outside the current view. It does not run a GNN, train a classifier, calculate an anomaly score, or evaluate attack-detection accuracy. The existing incident correlator and Investigator–Challenger–Judge workflow remain separate.
