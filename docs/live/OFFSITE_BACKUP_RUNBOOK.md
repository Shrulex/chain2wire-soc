# LIVE off-site encrypted backup publication

This runbook publishes **already age-encrypted** backup artifacts into a separately administered, versioned S3 bucket. It does not create the destination account, bucket, IAM policy, KMS key, object-lock policy, age identity, backup schedule, or a disaster-recovery site. The operator must provision and verify those independently.

## Security contract

- Input must be an age-encrypted archive (the binary age v1 header is checked) plus its SHA-256 sidecar. Plaintext files are not accepted as a backup format by policy; encrypt PostgreSQL backups with the age-enabled scripts and object snapshots with `services.live.object_backup` first.
- The publisher uses credentials dedicated to the off-site destination. It does not read or reuse the LIVE S3 access key.
- `LIVE_STORAGE_ADMIN_ID` and `OFFSITE_STORAGE_ADMIN_ID` must be different operator-defined identifiers. These values document the two administration scopes; they are **not cryptographic proof** that the accounts, organisation, region or administrators are independent. Verify ownership and access boundaries in the provider console and record that review outside this repository.
- The destination bucket must have versioning **Enabled**. Each object key is content-addressed by the encrypted archive SHA-256, and the script records the version ID.
- Each object is uploaded with S3 server-side encryption (`AES256` by default, or `aws:kms` with a dedicated KMS key). The tool downloads each exact uploaded version and recomputes its SHA-256 and byte count before reporting success.
- The publisher never uploads age private identities, plaintext dumps, plaintext telemetry, application credentials, PostgreSQL connection strings or KMS key material.
- Versioning is not immutable retention. For stronger protection against administrative deletion, configure S3 Object Lock (preferably Compliance mode where legally and operationally appropriate), retention, MFA delete where supported, and a separate recovery role. These controls must be independently tested; this script does not configure or attest to them.

## Provision the destination

Use a separate account or independently controlled storage tenant, not another bucket under the same LIVE service administrator. Create a private bucket in a chosen recovery region. Enable versioning, block all public access, enforce TLS, and configure bucket default encryption. Create a narrowly scoped publisher identity with only the required bucket-versioning read, object read/version read (`s3:GetObject` and `s3:GetObjectVersion` on AWS), and object-write permissions for the backup prefix. Create a separate read-only restore identity for recovery exercises. Do not give the LIVE runtime role destination credentials.

The bucket must not be the configured LIVE raw or evidence bucket. Select an off-site administration identifier that you can substantiate in your operational inventory. Review the bucket owner/account ID, region, administrators, access policies and credential provenance before treating it as off-site.

## Publish PostgreSQL ciphertext

First create and verify the age-encrypted PostgreSQL dump using the normal LIVE database backup procedure. Keep the matching private age identity separate from the destination. Then set the destination variables in the operator's shell or secret manager:

```bash
export SOC_MODE=LIVE
export LIVE_STORAGE_ADMIN_ID='live-prod-account-or-admin-domain'
export OFFSITE_STORAGE_ADMIN_ID='independent-backup-account-or-admin-domain'
export OFFSITE_S3_REGION='ap-south-1'
export OFFSITE_S3_ENDPOINT_URL='https://s3.ap-south-1.amazonaws.com'
export OFFSITE_S3_ACCESS_KEY_ID='destination-only-access-key'
export OFFSITE_S3_SECRET_ACCESS_KEY='destination-only-secret'
export OFFSITE_S3_SERVER_SIDE_ENCRYPTION='AES256'
```

For AWS IAM roles, leave both explicit access-key variables empty and set `OFFSITE_S3_USE_DEFAULT_CREDENTIALS=true` only when the process is running under the intended destination role. For KMS encryption, set `OFFSITE_S3_SERVER_SIDE_ENCRYPTION=aws:kms` and `OFFSITE_S3_KMS_KEY_ID` to the destination account's KMS key ARN/ID.

Publish the ciphertext and sidecar together:

```bash
python -m services.live.offsite_backup \\
  --archive "$BACKUP_FILE" \\
  --bucket "$OFFSITE_BACKUP_BUCKET" \\
  --prefix chain2wire/live/postgres
```

The tool refuses non-LIVE mode, missing/weak destination credentials (unless the default credential chain is explicitly selected), non-HTTPS custom endpoints, same LIVE/off-site administration identifiers, a bucket matching either configured LIVE data bucket, disabled bucket versioning, malformed/mismatched sidecars, conflicting content-addressed objects, unsupported encryption, and failed remote read-back verification.

## Publish LIVE object snapshots

Create the age-encrypted LIVE object snapshot with the existing `services.live.object_backup` command and the operator's age recipient. Publish that `.age` file with the same command above, changing the prefix to `chain2wire/live/objects`. The publisher is format-agnostic and stores only the encrypted archive and its checksum sidecar.

## Restore exercise

A successful upload is not a disaster-recovery test. On a separate recovery host:

1. Obtain the exact ciphertext and `.sha256` sidecar from the off-site destination using the separate restore identity.
2. Verify the downloaded sidecar and run the existing age-authenticated restore procedure against a **separate scratch recovery environment**, never over the live database or bucket.
3. Restore PostgreSQL and object snapshots using the matching private age identity, then verify table counts, audit-chain continuity, object hashes, tenant/mode boundaries and service startup.
4. Record the recovery host, source and destination account IDs, region, bucket version IDs, key-custody evidence, restore duration, recovery-point age, data loss (if any), and any failure. Do not claim RPO/RTO until repeated, timed exercises support those targets.

No destination has been provisioned or tested by this repository. The CI suite uses a fake S3 client to test publisher semantics; it cannot substitute for a real account-to-account transfer, an independent key-custody test, Object Lock validation or a full host-loss recovery exercise.

## Automated zero-purchase acceptance

The offsite publisher now has a dedicated CI integration exercise in [run #51537531567](https://github.com/Shrulex/chain2wire-soc/actions/runs/51537531567). It creates a PostgreSQL fixture, generates an age-encrypted dump, publishes the ciphertext and checksum sidecar through boto3 to a pinned Moto S3 API emulator with bucket versioning enabled, verifies server-side encryption metadata and remote GET read-back SHA-256/byte counts, and restores the encrypted backup on a separate GitHub-hosted runner.

- Artifact SHA-256: `8990d596c30c3981faaaf0428cd84157113d4faf328a385fdd15c186f57f7fc8`
- The artifact includes `s3-publish-report.json`, the age-encrypted dump, its checksum sidecar and a manifest.
- The S3 publish report records both encrypted objects as verified with real version IDs and matching remote SHA-256/byte counts.
- The separate-runner restore verifies the expected three-row count and deterministic data fingerprint.

Moto is an S3 API emulator, not an independent object-storage provider. The CI job does not prove that two storage administration domains are independently controlled, and GitHub artifact storage is not a durable disaster-recovery destination. The actual separate-account/bucket, key custody, retention/Object Lock and host-loss restore remain operator-side checks.


## Key custody

See [LIVE backup key custody and rotation](KEY_CUSTODY_AND_ROTATION.md) for the age identity separation, generation, offline custody, rotation, restore and loss procedures. The private age identity must remain outside the repository and CI. The CI Moto/cross-runner workflow verifies ciphertext publication and read-back only; it does not prove independent key custody or a durable off-site destination.


## Consolidated candidate verification

PR #292 exact-head workflow [#51578936535](https://github.com/Shrulex/chain2wire-soc/actions/runs/51578936535) passed both encrypted PostgreSQL backup and cross-runner restore jobs. This confirms the repository's zero-purchase CI backup/restore path. It does not change the external boundary above: no separately administered destination, offline operator key custody, Object Lock policy or independent host-loss restore has been provisioned or verified.
