# R1 — timestamp-semantics sensitivity analysis (30 December 2026)

## Purpose

Two hash-bound SynthChain v4 lineage audits were run against the same pinned archive using different timestamp policies. They produce materially different candidate counts. This sensitivity analysis records both results rather than choosing the larger number as the headline.

Pinned archive SHA-256 for both runs: `b07c3c2312b99887aa1e95a8db9bd56e79a453f789e29585767961906dd58893`.

## Run A — conservative serialized-timestamp matching

- Workflow: [#52771496684](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684)
- Artifact: [#18248094375](https://github.com/Shrulex/chain2wire-soc/actions/runs/52771496684/artifacts/18248094375)
- ZIP SHA-256: `738d56a284963872f38a9c7ba79db9feffafd0d5f8a214dd63300611ad2a5305`
- Lineage JSON SHA-256: `a081d7c0a07602477cd24aa348ec9e5c3b0993a44c1a1289ac513424b80d4e63`
- Code SHA in reviewer packet: `2517d5c6e956e02b516b3029df44691b9421486d`

The audit found 2,619 unique candidate links (3.1902% of 82,094 rows), zero reverse collisions, 77,157 no-exact-candidate rows, 2,312 insufficient-identifier rows and six unsupported raw-schema rows. All 2,619 candidates are in three SC4 Zeek members: 1,798 DNS, 424 file and 397 HTTP.

## Run B — UTC-naive normalization plus shared-precision OUTBOUND_CONN fallback

- Workflow: [#52772629560](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560)
- Artifact: [#18249278245](https://github.com/Shrulex/chain2wire-soc/actions/runs/52772629560/artifacts/18249278245)
- ZIP SHA-256: `aad20c0e077c10efea270b065895f49a49c59e4f373daaafdbab5eb9eeefc181`
- Lineage JSON SHA-256: `3df5e9a91d7cb58c8752ec7436d47b72a4d52799546565d91e60171be7d9a9c4`
- Code SHA in reviewer packet: `1f9ba98789531689de098fb3f1c28c5c310423ef`

This variant interprets timezone-naive ISO timestamps as UTC and, for OUTBOUND_CONN only, truncates a higher-precision timestamp to common serialized precision without rounding, requiring an exact complete five-field network tuple. It found 28,910 unique candidates (35.2157%), 5,144 ambiguous rows (6.2660%), 45,722 no-candidate rows, 2,312 insufficient-identifier rows, six unsupported-schema rows and zero reverse collisions. The unique candidates comprise 26,287 SC4 Suricata EVE rows, 2,619 SC4 Zeek rows and four SC1 Azure process rows. The ambiguous rows are all in SC4 Suricata EVE.

## Paired row-level comparison

The candidate row hashes show that all 2,619 conservative candidates are also present in the UTC-normalized result. The expanded policy adds 26,291 candidate rows, while separately exposing 5,144 ambiguous Suricata candidates. This is a method-sensitivity result, not independent confirmation that the additional links are correct.

| Policy | Unique candidates | Ambiguous | Unresolved / insufficient / unsupported |
|---|---:|---:|---:|
| Conservative serialized timestamp | 2,619 | 0 | 79,475 |
| UTC-normalized + shared-precision fallback | 28,910 | 5,144 | 48,040 |

## Decision

**Primary reported result remains the conservative 2,619-candidate audit.** The expanded result is retained as a sensitivity analysis only. The UTC interpretation is motivated by the publisher's UTC parsing convention, but publisher/custodian confirmation of timestamp semantics and independent blinded verification are still required before the additional candidates can be admitted. Both audits are candidate-generation outputs, not ground truth.

R1 remains **NOT_ADMITTED**. Neither result creates benign labels, event-level FPR/specificity, a paired graph/tabular efficacy result or a detection-lift claim. The reviewer packet must be bound to the exact audit/code hashes reviewed; decisions on one packet must not be transferred to the other.
