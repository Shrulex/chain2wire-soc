# Evidence database encryption, backup and restore

Chain2Wire-SOC has two independent SQLite evidence stores: the ingestion event/outbox database and the SOC records/incidents/decisions database. Both support SQLCipher encryption at rest. The full local Compose lab requires SQLCipher and requires separate keys for the two stores. The default CPU-only tests and intentionally read-only Render demonstration may use ordinary SQLite with synthetic/non-sensitive data; do not place real evidence in the hosted demo.

## Generate and protect keys

Generate two independent 256-bit keys (64 hexadecimal characters). Run this twice and store each value in a password manager or other operator-controlled secret store:

~~~bash
python -c "import secrets; print(secrets.token_hex(32))"
~~~

Set the results in an untracked local `.env` file:

~~~dotenv
EVENT_DATABASE_ENCRYPTION_KEY=<64-hex-character-event-key>
SOC_DATABASE_ENCRYPTION_KEY=<64-hex-character-soc-key>
~~~

The `.env.example` placeholders are intentionally invalid and must be replaced. Never commit `.env`, paste real keys into GitHub issues, test output, logs, or chat. The event key must not be reused as the SOC key. Key rotation requires an explicit database migration; changing a key against an existing encrypted database makes it unreadable. There is no password recovery. Losing a key means losing access to that database and its backups.

The full-lab Compose services set both `*_ENCRYPTION_REQUIRED=true`. They fail closed if the corresponding key is absent, malformed, or the SQLCipher driver is unavailable. The application checks that the loaded driver exposes SQLCipher and verifies access to the encrypted database before service startup completes.

## Migrate an existing plaintext database

Migrations create a new encrypted file and preserve the original plaintext file. Stop the relevant service first, make a separate backup, and use a destination path that does not already exist.

SOC evidence database:

~~~bash
export SOC_DATABASE_ENCRYPTION_KEY='<your-64-hex-soc-key>'
python -m services.soc.backup encrypt data/soc.sqlite3 data/soc.encrypted.sqlite3
python -m services.soc.backup verify data/soc.encrypted.sqlite3
~~~

Ingestion events and outbox:

~~~bash
export EVENT_DATABASE_ENCRYPTION_KEY='<your-64-hex-event-key>'
python -m services.ingestion.encrypt_database data/events.sqlite3 data/events.encrypted.sqlite3
~~~

After verifying row counts and reopening the new database with the correct key, update `SOC_DATABASE_PATH` or `EVENT_DB_PATH` to the encrypted filename and restart the corresponding service with its encryption-required flag enabled. Keep the original plaintext database in a separately protected location until the migration and restore procedure has been verified; remove plaintext copies only under the project’s retention policy. The migration never overwrites the source or an existing destination.

## Create and verify an encrypted SOC backup

The SOC backup CLI reads `SOC_DATABASE_ENCRYPTION_KEY` from the environment when the source database is encrypted. Use the same key for the source, backup, verification and restore:

~~~bash
export SOC_DATABASE_ENCRYPTION_KEY='<your-64-hex-soc-key>'
python -m services.soc.backup backup data/soc.encrypted.sqlite3 data/backups/soc-$(date -u +%Y%m%dT%H%M%SZ).sqlite3
python -m services.soc.backup verify data/backups/soc-<timestamp>.sqlite3
~~~

The operation:
- refuses in-memory databases and source/destination identity;
- refuses to overwrite an existing destination unless `--overwrite` is explicitly provided;
- uses SQLite's online backup API so committed WAL pages are included in a consistent snapshot;
- preserves encryption when the source is SQLCipher-encrypted;
- verifies `integrity_check`, `foreign_key_check`, and the required SOC tables;
- writes to a temporary file, flushes it, and atomically publishes the verified snapshot;
- applies 0600 permissions on POSIX systems.

The CLI emits a machine-readable JSON report with file size and record/incident/decision counts. It does not export individual records. Store backup files and the key separately, under different access controls.

## Restore

Restore an encrypted backup to a new path first, using the same key:

~~~bash
export SOC_DATABASE_ENCRYPTION_KEY='<your-64-hex-soc-key>'
python -m services.soc.backup restore data/backups/soc-<timestamp>.sqlite3 data/restore-test.sqlite3
python -m services.soc.backup verify data/restore-test.sqlite3
~~~

Stop the SOC API before changing its live database path. Keep a verified pre-restore copy and use `--overwrite` only when the destination is intentionally being replaced. Never restore into a path used by a running process.

## Persistence and deployment boundaries

- A local Docker Compose named volume (`soc_data` or `ingestion_data`) persists across container recreation unless explicitly deleted. Copy encrypted backups off the volume to a separately controlled location and periodically restore-test them.
- Render currently uses an ephemeral `/tmp` path on Free web services. It is not durable evidence storage and the hosted dashboard/API remain a read-only demonstration. Do not ingest real or irreplaceable telemetry into that deployment.
- Backups remain manual. There is no off-site replication, automatic retention deletion, backup alerting, or managed key vault. Operators must define backup frequency, retention and key custody.
- SQLCipher encrypts database pages, but the application process must have the key to read or write data. File encryption does not replace access control, TLS, producer authentication, host security or a separate backup/key-custody policy.
- SQLite remains a single-writer, single-file store. Encryption and backup/restore do not add horizontal scaling, replication, or high availability.

## Create, verify and restore an encrypted ingestion backup

The ingestion event/outbox database has its own backup CLI. It uses the separate EVENT_DATABASE_ENCRYPTION_KEY; never reuse the SOC key.

    export EVENT_DATABASE_ENCRYPTION_KEY='<your-64-hex-event-key>'
    python -m services.ingestion.backup backup data/events.encrypted.sqlite3 data/backups/events-$(date -u +%Y%m%dT%H%M%SZ).sqlite3
    python -m services.ingestion.backup verify data/backups/events-<timestamp>.sqlite3
    python -m services.ingestion.backup restore data/backups/events-<timestamp>.sqlite3 data/restore-test/events.sqlite3
    python -m services.ingestion.backup verify data/restore-test/events.sqlite3

The ingestion backup uses SQLite's online backup API so committed pages in the WAL are included in one consistent snapshot. It verifies integrity_check, foreign-key constraints, and the required events/outbox tables before publishing the backup. When the optional Sigma tables exist, their counts are included as well. SQLCipher encryption is preserved when the event key is supplied. The destination is written to a temporary file, verified, flushed and atomically published; by default it refuses to replace a destination that already exists. Restore is a verified backup-to-file operation, not an in-place restore of a live database.

The JSON report includes event, outbox, pending-outbox, Sigma-rule and Sigma-match counts. It does not export record contents. POSIX destination permissions are restricted to the current user. Store encrypted backups separately from the event key.

The SOC and ingestion backup commands are separate because they use different keys and different schemas. Both should be restore-tested regularly. Scheduling, off-site replication, backup retention/rotation and alerting remain operator-managed; no paid service or automatic cloud backup is introduced.
