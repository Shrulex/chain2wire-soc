# GitHub Actions usage guardrails

## Purpose

The account received an included-usage alert for GitHub Actions: 2,700 of 3,000 included minutes consumed, with the allowance due to reset on 2027-01-01. The exact remaining allowance must be rechecked in GitHub Billing before further high-cost validation. This repository must not incur paid Actions overage.

## Operating policy through the reset

- Treat the remaining included Actions allowance as a hard finite budget; do not use paid runners or purchase additional minutes.
- Full application CI and dependency/static-security audits run on pull requests that change application, service, shared schema, deployment, dependency, or test code.
- Documentation-only and research-only changes do not run the full application suite.
- Full application CI and the dependency/security audit are not duplicated automatically on the merge push. Their pull-request result is the pre-merge gate for the tested tree.
- Redpanda broker integration runs only for changes to the relay/broker path, on the dedicated verification branches, or by explicit manual dispatch; the `main` push trigger is removed.
- Sigstore provenance preparation is manual rather than running on every routine commit. Public Rekor publication remains opt-in.
- The SmartBugs external-data parser preflight runs only when its parser/extractor code changes or when manually dispatched.
- Superseded runs are canceled by workflow concurrency groups.
- CISA KEV, malicious-package manifests, OpenSSF admission, public telemetry, public Sigma, and OSV compatibility checks remain path-scoped pull-request/manual workflows; duplicate `main` push executions are removed and superseded PR runs are canceled.
- DIVE research preflights are manual-only until the included Actions allowance resets; SmartBugs parser preflight remains tied to the relevant application parser PR changes.
- Do not repeatedly rerun successful jobs. Rerun only the failed job after diagnosing a concrete transient failure.

## Required merge discipline

1. Use pull requests for all application changes.
2. Wait for the applicable full CI and dependency/security checks before merging.
3. Run the broker integration check only when relay, broker, schema, database, or transport-security code changes.
4. Use manual dispatch for full hosted verification, provenance generation, or dataset compatibility checks only when a release decision requires them.
5. After the allowance resets, review actual usage before restoring schedules or broad push triggers.

## Account-level hard stop

In GitHub **Settings → Billing & licensing → Budgets and alerts**, create a **GitHub Actions** budget of **$0** at the personal account scope. Enable the stop-usage behavior when offered. GitHub documents that personal user-level budgets are enforced as a hard stop. This prevents metered Actions overage; when included usage is exhausted, further eligible work must wait for the next reset.

GitHub repository integration cannot change personal billing budgets. Do not add a payment method, upgrade the plan, or purchase additional usage to work around a blocked run.

## What this does not do

- It does not alter the Render Free services.
- It does not change the SOC runtime or data.
- It does not imply that a skipped workflow passed.
- It does not disable required pull-request tests for actual application changes.
- It does not turn synthetic CI scenarios into real-world detection evidence.


## Changes prepared on `engineering/actions-minute-guardrails`

- `ci.yml`: full application and dashboard tests run on relevant pull requests or manual dispatch, not again on every merge push; docs/research-only changes are ignored; superseded PR runs are canceled.
- `dependency-security-audit.yml`: dependency and Bandit/npm audits run on relevant pull requests or manual dispatch; weekly schedule and post-merge duplicate are paused.
- `relay-runtime-smoke.yml`: removed the main push trigger; relay runtime remains available on dedicated verification branches, relevant PR changes, or manual dispatch.
- `sigstore-source-provenance.yml`: provenance preparation is manual; public Rekor publication remains separately opt-in.
- Path-specific real-input and threat-feed workflows: removed duplicate main-push runs, retained relevant PR/manual validation, and added cancellation for stale PR heads.
- DIVE schema, record, recursive-schema, and opcode-family research workflows: manual-only pending restoration of the included Actions budget.
- SmartBugs Curated parser preflight: changed to relevant parser/extractor PR changes or manual dispatch, avoiding an automatic post-merge rerun.

These trigger changes are a budget-preserving compromise, not evidence that the workflows passed after modification. The PR must be reviewed and its applicable checks must pass before merge.
