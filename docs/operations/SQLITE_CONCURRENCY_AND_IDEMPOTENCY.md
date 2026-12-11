# SQLite concurrency and idempotency contract

## Scope

The ingestion EventStore and SOC evidence store use SQLite for the zero-purchase local/CI path. The stores are designed for multiple independent API worker connections on one host, not for horizontally scaled distributed writes across machines.

Both stores:
- enable WAL journal mode;
- set a 5,000 ms SQLite busy timeout;
- use synchronous=FULL;
- keep database files private on POSIX systems where file permissions are supported;
- use parameterized SQL for data values;
- keep event/record IDs as primary keys.

## Ingestion event and outbox atomicity

The ingestion EventStore add_event method uses BEGIN IMMEDIATE before checking the event ID. It compares canonical SHA-256 identity, inserts the event and its outbox row in the same transaction, then commits. An identical replay returns a duplicate result without creating a second outbox item. Reuse of the ID with different content raises EventConflictError; the transaction is rolled back.

If a caller omits the source timestamp, its generated ingest timestamp is excluded from the idempotency identity. A timestamp explicitly supplied by the source remains part of the identity. The persisted record retains the first accepted payload.

## SOC record atomicity

The SQLiteSocStore add_record method also uses BEGIN IMMEDIATE before checking the record ID. This makes duplicate and conflict outcomes deterministic across independent SQLite connections rather than relying only on a per-instance Python lock. An identical record returns false; a reused record ID with a different canonical request digest raises RecordConflictError. Both outcomes leave exactly one stored row.

## Verification

tests/test_sqlite_concurrency.py starts 12 independent store instances against the same SQLite file and synchronizes their writes with a barrier. It checks four races:
1. identical ingestion-event replay;
2. conflicting ingestion-event ID reuse;
3. identical SOC-record replay;
4. conflicting SOC-record ID reuse.

For each store, the test checks the single winning insert, the expected duplicate/conflict outcomes, and the final persisted row/outbox count. These are concurrency correctness tests, not a throughput or capacity benchmark.

## Operational limits

SQLite supports concurrent readers and serializes writers. WAL and BEGIN IMMEDIATE protect the idempotency check-and-insert sequence, but they do not make SQLite a distributed multi-writer database. The 12-connection test does not establish:
- throughput, saturation or latency SLAs;
- cross-host write coordination;
- broker/database high availability or replication;
- backup automation or restore-point objectives;
- recovery from host loss or Render's ephemeral filesystem.

Keep the SOC database on durable local storage for real evidence. The hosted Render demonstration remains read-only and uses ephemeral storage; do not import genuine evidence or production datasets into that demo.
