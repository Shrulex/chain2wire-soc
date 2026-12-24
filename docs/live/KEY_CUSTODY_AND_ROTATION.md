# LIVE backup key custody and recovery identity handling

This document describes the operator-controlled key boundary for Chain2Wire-SOC. It uses open-source age for client-side backup encryption. It does not provision a paid KMS, secret manager, storage account or recovery host.

## Key separation

Maintain independent material for these purposes:

1. **Age backup identity:** private key used only to decrypt encrypted PostgreSQL dumps and object snapshots; public recipient used for backup creation.
2. **LIVE application secrets:** JWT signing key, database runtime credential, S3/MinIO credentials and Kafka TLS private keys. These are not backup decryption keys.
3. **Off-site destination credentials:** publisher identity and separate read-only restore identity. Neither is available to the LIVE runtime.
4. **Optional destination KMS key:** only when the destination provider's server-side encryption uses a separately administered KMS key. This is additional to age encryption, not a replacement.

Never reuse the age private identity as an application secret, S3 credential or KMS key. Do not place the age identity in the repository, .env, container image, GitHub Actions artifacts, telemetry, shell history, issue, or application log.

## Generate and record an age identity

Install the open-source age and age-keygen tools from the operating-system package manager. Generate the key on a trusted operator workstation:

~~~bash
umask 077
age-keygen -o chain2wire-live-backup-identity.txt
age-keygen -y chain2wire-live-backup-identity.txt
sha256sum chain2wire-live-backup-identity.txt
~~~

The age-keygen -y output is the public recipient. Store the private identity in at least two operator-controlled offline locations with separate access controls. Record the identity fingerprint and the public recipient in the organisation's restricted recovery inventory; do not record the private identity there.

For a team, define at least two named custodians and a documented retrieval/approval procedure. The repository cannot verify that the custodians are independent or that the offline copies remain readable.

## Backup creation

Set only the public recipient in the backup environment:

~~~bash
export SOC_MODE=live
export AGE_RECIPIENT='<age1... public recipient>'
export BACKUP_ENCRYPTION=age
export BACKUP_OUTPUT_DIR=/secure/backup-staging
bash scripts/backup_soc_database.sh
~~~

The backup script streams pg_dump directly into age, writes an encrypted archive and SHA-256 sidecar, uses restrictive permissions, and refuses to overwrite existing artifacts. Plaintext dumps are not written to the staging directory.

For LIVE object snapshots, use the existing age-encrypted object archive workflow. Publish only .age ciphertext and its checksum sidecar with services.live.offsite_backup; never upload the private identity.

## Restore and verification

On a separately administered recovery host:

1. Retrieve the encrypted archive and matching checksum sidecar with the destination's read-only restore identity.
2. Verify the checksum before decryption.
3. Retrieve the age identity from the approved offline custody process.
4. Decrypt to a protected scratch location and restore to an isolated scratch PostgreSQL database or object bucket.
5. Verify schema, table/tenant counts, evidence hashes, audit-chain continuity, service startup and mode isolation.
6. Record archive version IDs, identity fingerprint, source/destination storage identifiers, restore start/end UTC, recovery-point age, missing records, and test outcome.

Never decrypt over a live database or restore into the production bucket during a test. A successful S3 upload/read-back is not a recovery exercise.

## Rotation and compromise

- Rotate the destination publisher/restore credentials independently of the age identity.
- If the age private identity is suspected compromised, generate a new identity, update the public recipient, re-encrypt new backups, and preserve a controlled transition plan for older archives.
- Do not destroy an old identity until all backups that depend on it have expired under the approved retention policy and a restore has been verified using the new recovery set.
- If an identity is lost, ciphertext encrypted only to that recipient is not recoverable. There is no password reset.
- Record key generation, custody transfer, restore access and retirement events in an independently protected audit record.

## Zero-purchase boundary and outstanding operator actions

The repository includes encrypted backup/restore scripts, SHA-256 checks, a versioned S3 publisher, and CI coverage using Moto and cross-runner GitHub artifacts. These are open-source/reproducible engineering tests.

Still required outside the repository:

- create and maintain an actually separate destination account or independently administered storage tenant;
- verify its owner, administrators, region, access policies, versioning, retention and optional Object Lock;
- place the age identity into independently controlled offline custody and test retrieval;
- run repeated restore drills on a separate recovery host and measure RPO/RTO.

No destination account, KMS key, off-site host or independent custodian is asserted to exist. No paid service or payment setup is required by the repository code.
