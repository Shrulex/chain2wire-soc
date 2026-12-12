# Telemetry import contract

This document describes the local ingestion boundary. It does not claim that every vendor schema is normalized or that imported telemetry is automatically treated as an incident.

## Supported inputs

| Format | Behaviour | Boundaries |
|---|---|---|
| JSON / JSONL | Object documents, arrays of objects, or one JSON object per line | Unknown attributes are bounded; malformed JSONL rows are reported individually. |
| OCSF JSON | Maps common Base Event and identity/network fields | Validates required base attributes only; this is not complete class-specific OCSF conformance. |
| GELF JSON | GELF 1.0/1.1 JSON messages, including common underscore-prefixed extensions | Supports JSON documents and JSONL records; GELF UDP/TCP transport listeners are not part of this file importer. |
| CSV / TSV | Header-based tables with alias matching and explicit canonical-field mapping | Missing trailing columns are marked absent; extra columns and duplicate headers are rejected. |
| Zeek JSONL / TSV | Connection-style records and Zeek #fields/#separator files | Unsupported Zeek log families need a field map or a new adapter. |
| CEF | One CEF record per line | Extension parsing is limited to key/value fields; vendor-specific escaping should be verified against source exports. |
| RFC5424 syslog | One RFC5424 message per line | RFC3164/BSD syslog is not supported by this adapter. |
| XML | Windows Event XML (Event/System/EventData) and generic XML field mappings | Uses defusedxml; DTDs and entity declarations are rejected. Binary .evtx files are not supported. |
| Gzip-wrapped text or PCAP | One `.gz` wrapper around any supported text input or PCAP/PCAPNG file | Decompressed output is capped at 10 MiB; corrupt/truncated streams and expansion beyond the cap are rejected. ZIP, tar, nested archives and multi-file archives are not accepted. |
| PCAP / PCAPNG | Streaming extraction of bidirectional IPv4/IPv6 flow summaries over TCP/UDP and other IP protocols | The 10 MiB upload cap, 50,000-packet cap and 5,000 unique-flow cap apply. Packet payloads, application content, TLS keys, DNS names and reassembled sessions are not retained. Non-IP link-layer frames are skipped. |

## Common processing and privacy rules

- The ingestion API applies an outer body limit of 10 MiB to `POST /api/v1/ingest`; the parser independently limits uploads to 10 MiB, 5,000 normalized records and 256 KiB per text record. Other mutation routes default to 1 MiB, with the Sigma YAML import capped at 16 KiB and GitHub PR webhooks capped at 1 MiB. Both declared Content-Length and streamed/chunked request bodies are bounded.
- PCAP import has an additional 50,000-packet processing ceiling.
- Source bytes are used to compute a digest; raw log lines and packet payloads are not persisted.
- Secret-like attribute names and common inline credential patterns are redacted before bounded attributes are stored.
- IP addresses and host/user/process metadata may still be sensitive personal or operational information. Operators must obtain authorization and apply their own retention/access policy before importing.
- Missing source timestamps are marked ingest_time; naive timestamps are marked assumed_utc. These must not be treated as accurate source event times.
- Imported records are context only. They do not independently create incidents or provenance graph edges. Incident correlation still requires explicit identifiers or evidence references.
- Partial batches retain accepted rows and return row-level errors. Malformed document framing, unsupported binary formats, corrupt/truncated gzip streams, over-limit uploads and unsafe XML fail with clear validation messages.

## Examples

Run the local-only ingestion service:

    python -m pip install -e ".[dev,service,graph]"
    uvicorn services.ingestion.main:app --host 127.0.0.1 --port 8001

Inspect supported formats and limits:

    curl http://127.0.0.1:8001/api/v1/ingest/formats

Upload a Windows Event XML export:

    curl -X POST http://127.0.0.1:8001/api/v1/ingest \
      -H "X-Source-Format: xml" \
      -H "X-Source-Name: Security-event-export.xml" \
      --data-binary @Security.xml

Upload a PCAP/PCAPNG capture (a single gzip wrapper such as `capture.pcap.gz` is also accepted):

    curl -X POST http://127.0.0.1:8001/api/v1/ingest \
      -H "X-Source-Format: auto" \
      -H "X-Source-Name: perimeter-capture.pcapng" \
      --data-binary @capture.pcapng

The API is deliberately bound to loopback in this quickstart. Remote ingestion requires INGEST_API_TOKEN and a properly secured deployment path.


The outer request-size middleware is implemented in `shared/request_body_limits.py` and is shared by the SOC and ingestion FastAPI applications. It rejects oversized requests before parsing/storage and retains the route-local size checks described above.
