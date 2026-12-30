# R1 — timestamp-policy comparison and blinded review handoff (30 December 2026)

## Latest reproducible run

- Workflow: [#52776958182](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182)
- Workflow head commit: `9ce58b757aef779804942944dbf0deaf35dbe17e`
- Workflow merge commit recorded in the reviewer manifest: `3ab98ad4a32383dfb090ee4724cdd5d2277dbd72`
- Artifact: [#18251906308](https://github.com/Shrulex/chain2wire-soc/actions/runs/52776958182/artifacts/18251906308)
- Artifact ZIP SHA-256: `5cdadd9d69ee831743c61e2bb8322b22eccef01449301a1b7a44acae04f0d903`
- Full UTC audit JSON SHA-256: `1e70bae7a588b5b25484cdd1d539d25c843411bae3a8263d683bbbc9af3c0e29`
- Policy-comparison JSON SHA-256: `9d21ce78a6065ffdabac65068cdb33e15f7b6f093cc4e9fe69888416f4e709c6`
- Reviewer manifest SHA-256: `832ed4e2227d14cfcfab9ab1138b8988c348785e341652eeed4e406bcc865413`
- Pinned publisher archive SHA-256: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`

The workflow computes both timestamp policies against the same pinned archive and records the row-hash overlap. The conservative audit keeps timezone-naive timestamps distinct from offset-aware timestamps. The UTC policy interprets naive ISO timestamps as UTC. The public archive does not contain the publisher's parser implementation; the paper describes canonical timestamp normalization to a consistent time basis, but this does not independently prove that every naive timestamp is UTC.

## Results by timestamp policy

| Status | Conservative: naive timestamps distinct | UTC-normalized policy |
|---|---:|---:|
| Unique candidates | 2,623 | 28,910 |
| Ambiguous matches | 0 | 5,144 |
| No exact candidate | 77,153 | 45,722 |
| Insufficient shared identifiers | 2,312 | 2,312 |
| Unsupported raw schema | 6 | 6 |

Conservative unique candidates comprise 2,619 SC4 Zeek records (1,798 DNS, 424 file and 397 HTTP) plus four SC1 Azure process records. The earlier 2,619-only conservative count is superseded: the latest audit correctly passes the selected timestamp policy into CSV raw-record normalization and therefore includes the four Azure process candidates.

UTC-normalized unique candidates comprise 26,287 SC4 Suricata EVE records, 2,619 SC4 Zeek records and four SC1 Azure process records. All 2,623 conservative candidates are shared with the UTC result; the UTC policy adds 26,287 unique candidates and produces 5,144 ambiguous Suricata EVE rows. There are zero distinct-only candidates and zero reverse collisions in either policy.

**Decision:** use the 2,623 conservative candidates as the primary candidate-lineage result. Treat the 26,287 UTC-only candidates and 5,144 ambiguous rows as assumption-sensitive until publisher/custodian timestamp semantics and independent review confirm them. Neither set constitutes ground truth or admits the dataset.

## Blinded review packet

The current workflow builds two separate reviewer CSVs, each with 300 tasks sampled using seed `20261230`:
- 100 proposed unique links to verify.
- 100 ambiguous matches to adjudicate.
- 100 unresolved rows to investigate.

Reviewer 1 file SHA-256: `6abffc376af66ac4ae24c2f1b43fd6a5836bcf430dd33915e7382aacaf8f4e7e`  
Reviewer 2 file SHA-256: `e6493d6f08bffb7516a2257204e8b0aeb493b967de0a2e8bfec28f794c7b4c19`

Each file contains only its own verdict column; the other reviewer's verdict field is excluded. The manifest binds both files to the archive hash, audit schema and generation code. Distribute the two CSVs separately. Reviewers must not see verifier predictions, model scores or graph/tabular outputs. A third independent adjudicator resolves disagreements. The packet is not an admission decision and does not create benign labels.

## Admission and experiment boundary

R1 remains **NOT_ADMITTED** until both independent reviewers complete the packet, disagreements are adjudicated, and the publisher/custodian attests the source mapping and timestamp semantics. The paired graph/tabular detector experiment has not been run on an admitted cohort. No event-level FPR, specificity, precision or detection-lift claim is permitted.
