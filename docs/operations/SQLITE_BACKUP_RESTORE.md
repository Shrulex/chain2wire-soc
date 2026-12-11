# SOC SQLite backup and restore

The SOC evidence store uses SQLite with WAL journaling, synchronous=FULL, foreign-key enforcement, a busy timeout, and restrictive file permissions where POSIX mode bits are available. A live file-backed database can be backed up consistently while the service is running using SQLite's online backup API.

## Create and verify a backup

Run from the repository root or from the SOC API container:

~~~bash
python -m services.soc.backup backup /app/data/soc.sqlite3 /app/data/backups/soc-$(date -u +%Y%m%dT%H%M%SZ).sqlite3
python -m services.soc.backup verify /app/data/backups/soc-20261211T200000Z.sqlite3
~~~

The operation:
- refuses in-memory databases and source/destination identity;
- refuses to overwrite an existing destination unless --overwrite is provided;
- uses SQLite's online backup API so committed WAL pages are included in a consistent snapshot;
- verifies integrity_check, foreign_key_check, and the required SOC tables;
- writes to a temporary file in the destination directory, flushes it, and atomically publishes the verified snapshot;
- applies 0600 permissions on POSIX systems.

The CLI emits a machine-readable JSON report with file size and record/incident/decision counts. It does not export individual records.

## Restore

Restore to a separate database path first:

~~~bash
python -m services.soc.backup restore /app/data/backups/soc-20261211T200000Z.sqlite3 /app/data/restore-test.sqlite3
python -m services.soc.backup verify /app/data/restore-test.sqlite3
~~~

Stop the SOC API before replacing its live database. Keep a verified pre-restore copy and use --overwrite only when the destination is intentionally being replaced. Never restore into a path used by a running process.

## Persistence boundaries

- A local Docker Compose named volume (soc_data) persists across container recreation unless the volume is explicitly deleted. Copy backups off that volume to a separately controlled location and periodically restore-test them.
- Render currently uses /tmp/chain2wire-soc.sqlite3 on a Free web service. /tmp is ephemeral and can be lost on restart or redeploy. This CLI does not make Render durable and does not provide an off-host backup. Do not ingest real or irreplaceable telemetry into that hosted demo.
- There is no automatic schedule, retention deletion, off-site replication, encryption-at-rest layer, or backup alerting. Those require operator-managed storage and key/retention policy; the Free Render deployment is not a suitable evidence-retention system.
- SQLite remains a single-writer, single-file store. Backup/restore improves recoverability but does not add horizontal scaling, replication, or high availability.
