# OpTC TAR streaming profiler

The corrected OpTC feasibility gate prohibits extracting multi-gigabyte daily TAR archives merely to inspect schema and lineage. The existing TAR inventory reads headers only. This tool adds a bounded, read-only content pass for explicitly selected JSONL/NDJSON members.

## Safety and evidence boundary

- The complete uncompressed TAR is SHA-256 hashed by the metadata inventory before selected members are read.
- Only explicitly named, unique, regular-file members are opened. Absolute paths, parent traversal, duplicate/case-colliding names, links, non-regular files and non-JSONL members are rejected.
- No member is extracted to the filesystem, and no code or executable content is run.
- Plain JSONL/NDJSON and gzip-compressed JSONL/NDJSON members are streamed with independent caps on archive size, member size, record count, line size, decompressed bytes per member, total decompressed bytes and selected member count.
- The member prefix SHA-256 hashes decompressed bytes actually read. It is a complete content hash only when content_complete is true; record-limited reports explicitly mark the prefix incomplete.
- The profiler reports schema keys, action/object types, timestamp fields, duplicate IDs/process objects, known PID sentinels, missing module hashes, FLOW-OPEN acuity issues, path styles, and exact-string candidate overlap between eCAR-BRO bro-id values and BRO candidate fields.
- Exact string overlap is diagnostic only. It does not establish a semantic join, causal relationship, or correct event identity.
- It never assigns malicious/benign labels, admits ground truth, or emits detection metrics.

## Usage

Run only after the corrected OpTC dataset terms and permitted use have been reviewed. First use the TAR inventory tool to inspect the archive member list. Then select exact member paths from that report:

    python -m eval.optc_tar_inventory /data/optc/selected-day.tar \
      --max-archive-bytes 17179869184 \
      --max-members 50000 \
      --output artifacts/optc/member-inventory.json

    python -m eval.optc_tar_profiler \
      --archive /data/optc/selected-day.tar \
      --ecar-member path/from/archive/ecar.jsonl \
      --ecar-bro-member path/from/archive/ecar-bro.jsonl \
      --bro-member path/from/archive/bro.jsonl \
      --max-archive-bytes 17179869184 \
      --max-member-bytes 536870912 \
      --max-records-per-member 250000 \
      --max-uncompressed-bytes-per-member 536870912 \
      --max-total-uncompressed-bytes 2147483648 \
      --output artifacts/optc/selected-day-profile.json

Repeat each member argument for additional files of the same group. Keep archive inventory and profiler outputs together with the exact archive SHA-256, selected member names and source terms review. Do not raise limits without confirming available storage, CPU time and review capacity.

## Current research decision

This tool removes an engineering obstacle to a bounded schema/errata feasibility check. It does not change the dataset manifest: corrected OpTC remains not admitted, no source terms have been accepted, no event-level ground-truth mapping has been completed, and no model training or detection-performance benchmark is authorised by this tool.
