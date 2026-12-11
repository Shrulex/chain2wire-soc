# Server-side telemetry search

The telemetry page uses the SOC evidence store's filtered search endpoint rather than loading a fixed first page and filtering in the browser.

## Endpoint

GET /api/v1/telemetry/search

Supported query parameters:
- q: bounded substring search across record ID, investigation scope, source, host, user, process, executable/command line, IP, message, record digest and explicit provenance identifiers (maximum 128 characters);
- category: exact case-insensitive normalized category;
- outcome: success, failure or unknown;
- severity_min and severity_max: integers from 0 through 10;
- start_time and end_time: ISO 8601 timestamps with an explicit timezone offset;
- limit: 1–500 (default 100);
- offset: 0–100000 (default 0).

The response contains items, total, limit, offset, has_more and filters_applied. Invalid dates, naive timestamps, reversed ranges, invalid severity ranges and out-of-bounds pagination return HTTP 422.

Timestamp comparisons use SQLite's julianday conversion so ISO timestamps with different offsets are compared as instants rather than lexicographic strings. Filtering and paging occur in SQLite before Pydantic parsing and dashboard rendering. The existing /api/v1/telemetry/events array endpoint is retained for backward compatibility.

No raw payload storage or incident verdict behaviour changes. Telemetry remains separate context unless explicit provenance references connect it to a detector alert or verifier record.
