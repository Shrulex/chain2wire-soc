"""Optional, provenance-safe publishing of static sink candidates to the SOC.

Only stable identifiers and SHA-256 digests are sent. Raw source snippets are
never persisted. Publishing is explicit per request and never creates alerts.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


MAX_CANDIDATES_PER_BATCH = 100
PUBLISH_TIMEOUT_SECONDS = 5.0
MAX_PUBLISH_RESPONSE_BYTES = 64 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        # Never forward the candidate-write bearer token to another origin.
        return None


def _is_local_host(hostname: str | None) -> bool:
    return hostname in {"localhost", "127.0.0.1", "::1"}


def validate_soc_target(api_url: str, token: str) -> str:
    if not isinstance(api_url, str) or not api_url.strip():
        raise ValueError("SOC_API_URL must be configured to publish candidates")
    if not isinstance(token, str) or not token.strip() or len(token) > 4096:
        raise ValueError("SOC_CANDIDATE_WRITE_TOKEN must be configured")
    parsed = urlsplit(api_url.strip())
    if (
        parsed.scheme not in {"https", "http"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("SOC_API_URL must be an absolute HTTP(S) origin/base path")
    if parsed.scheme != "https" and not _is_local_host(parsed.hostname.lower()):
        raise ValueError("SOC_API_URL must use HTTPS except for localhost development")
    return api_url.strip().rstrip("/") + "/api/v1/code-candidates/batch"


def _stable_event_id(identity: dict[str, Any]) -> str:
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return "static-candidate:" + digest


def build_candidate_payloads(
    request_context: Any,
    graph: Any,
    candidates: list[Any],
    *,
    source: str,
    candidate_scores: dict[tuple[str, str], float] | None = None,
    model_version: str | None = None,
) -> list[dict[str, Any]]:
    """Build typed records without including source code or candidate snippets."""
    if len(candidates) > MAX_CANDIDATES_PER_BATCH:
        raise ValueError(
            f"static candidate batch exceeds {MAX_CANDIDATES_PER_BATCH} records"
        )
    graph_id = str(graph.graph_id)
    source_sha256 = str(graph.source_sha256)
    payloads: list[dict[str, Any]] = []
    for candidate in candidates:
        evidence_sha256 = hashlib.sha256(
            candidate.evidence.encode("utf-8", errors="strict")
        ).hexdigest()
        score = (candidate_scores or {}).get((graph_id, candidate.node_id))
        scored = score is not None
        if scored:
            if model_version is None or not model_version.strip():
                raise ValueError("GNN-scored candidates require a non-empty model_version")
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0.0 <= float(score) <= 1.0:
                raise ValueError("GNN candidate scores must be finite probabilities in [0, 1]")
            score = round(float(score), 8)
        identity = {
            "scenario_id": request_context.scenario_id,
            "pr_id": request_context.pr_id,
            "commit_sha": request_context.commit_sha,
            "build_id": request_context.build_id,
            "container_id": request_context.container_id,
            "source": source,
            "repository": request_context.repository,
            "file_path": request_context.file_path,
            "language": graph.language,
            "source_sha256": source_sha256,
            "graph_id": graph_id,
            "node_id": candidate.node_id,
            "rule_id": candidate.rule_id,
            "sink_symbol": candidate.sink_symbol,
            "category": candidate.category,
            "candidate_evidence_sha256": evidence_sha256,
            "extractor_version": graph.extractor_version,
            "model_scored": scored,
            "gnn_score": score,
            "model_version": model_version if scored else None,
        }
        payloads.append({
            "event_id": _stable_event_id(identity),
            "event_type": "code_static_candidate",
            "scenario_id": request_context.scenario_id,
            "pr_id": request_context.pr_id,
            "commit_sha": request_context.commit_sha,
            "build_id": request_context.build_id,
            "container_id": request_context.container_id,
            "source": source,
            "repository": request_context.repository,
            "file_path": candidate.file_path,
            "language": graph.language,
            "rule_id": candidate.rule_id,
            "sink_symbol": candidate.sink_symbol,
            "category": candidate.category,
            "code_graph_id": graph_id,
            "code_node_id": candidate.node_id,
            "line_start": candidate.line_start,
            "source_sha256": source_sha256,
            "candidate_evidence_sha256": evidence_sha256,
            "extractor_version": graph.extractor_version,
            "candidate_status": "static_candidate_not_a_verdict",
            "model_scored": scored,
            **({"gnn_score": score, "model_version": model_version} if scored else {}),
            "verified": False,
            "evidence_refs": [
                f"codegraph:{graph_id}",
                f"rule:{candidate.rule_id}",
                f"candidate-evidence-sha256:{evidence_sha256}",
            ],
        })
    return payloads


def publish_candidate_payloads(
    api_url: str,
    token: str,
    candidates: list[dict[str, Any]],
    *,
    timeout: float = PUBLISH_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Publish one bounded batch using a dedicated bearer token and no redirects."""
    if not candidates:
        return {"status": "no_candidates", "inserted": 0, "duplicates": 0}
    if len(candidates) > MAX_CANDIDATES_PER_BATCH:
        raise ValueError(
            f"static candidate batch exceeds {MAX_CANDIDATES_PER_BATCH} records"
        )
    target = validate_soc_target(api_url, token)
    body = json.dumps(
        {"candidates": candidates},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    if len(body) > 900 * 1024:
        raise ValueError("static candidate batch exceeds the 900 KiB publisher limit")
    request = Request(
        target,
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
    )
    opener = build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            response_body = response.read(MAX_PUBLISH_RESPONSE_BYTES + 1)
            if len(response_body) > MAX_PUBLISH_RESPONSE_BYTES:
                raise RuntimeError("SOC candidate publisher response exceeds size limit")
            if response.status != 200:
                raise RuntimeError(
                    f"SOC candidate publisher returned HTTP {response.status}"
                )
    except HTTPError as exc:
        raise RuntimeError(
            f"SOC candidate publisher returned HTTP {exc.code}"
        ) from None
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(
            f"SOC candidate publisher unavailable: {type(exc).__name__}"
        ) from None

    try:
        result = json.loads(response_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("SOC candidate publisher returned invalid JSON") from None
    if (
        not isinstance(result, dict)
        or result.get("record_type") != "code_static_candidate"
        or not isinstance(result.get("inserted"), int)
        or not isinstance(result.get("duplicates"), int)
        or result.get("alerts_created") != 0
    ):
        raise RuntimeError("SOC candidate publisher returned an invalid acknowledgement")
    return {
        "status": "persisted",
        "inserted": result["inserted"],
        "duplicates": result["duplicates"],
        "total": len(candidates),
        "alerts_created": 0,
        "candidate_status": "static_candidate_not_a_verdict",
    }
