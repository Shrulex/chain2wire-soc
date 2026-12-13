"""FastAPI entry point for M2 code-graph extraction and model scoring."""
from __future__ import annotations

import hmac
import os
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from services.graph_ml.attention_slices import (
    attention_edges_from_pyg,
    extract_attention_guided_slice,
)
from services.graph_ml.extractor import extract_code_graph
from services.graph_ml.package_hooks import extract_npm_manifest_graph, attach_setup_py_hooks
from services.graph_ml.sink_candidates import find_sink_candidates
from services.graph_ml.package_analysis import analyze_npm_package_sources
from services.graph_ml.npm_archive import ArchiveLimitError, read_npm_package_archive
from services.graph_ml.scoring import score_sink_candidates
from services.graph_ml.pyg_adapter import to_pyg_heterodata
from services.graph_ml.slices import extract_source_slice
from shared.schemas import CodeSliceAlert, LayerSource
from shared.http_security import WriteRateLimitMiddleware
from shared.request_body_limits import RequestBodyLimitMiddleware
from shared.request_logging import SafeRequestLoggingMiddleware
from services.graph_ml.soc_adapter import (
    build_candidate_payloads,
    publish_candidate_payloads,
)


class CodeAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1, max_length=128)
    repository: str = Field(min_length=3, max_length=256)
    file_path: str = Field(min_length=1, max_length=1024)
    source_code: str = Field(min_length=1, max_length=1_000_000)
    language: str | None = Field(default=None, max_length=32)
    pr_id: str | None = Field(default=None, max_length=128)
    commit_sha: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{7,64}$")
    build_id: str | None = Field(default=None, max_length=256)
    container_id: str | None = Field(default=None, max_length=256)
    alert_id: str | None = Field(default=None, max_length=256)
    persist_candidates: bool = False


class PackageSourceFile(BaseModel):
    """One already-extracted source file; package code is parsed but never executed."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=1024)
    source_code: str = Field(min_length=1, max_length=1_000_000)

    @field_validator("path")
    @classmethod
    def validate_relative_source_path(cls, value: str) -> str:
        if (
            value != value.strip()
            or value.startswith("/")
            or "\\" in value
            or "\x00" in value
            or ":" in value.split("/", 1)[0]
        ):
            raise ValueError("package file path must be a clean relative POSIX path")
        parts = value.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            raise ValueError("package file path must not contain empty, dot, or parent segments")
        if value != "package.json" and PurePosixPath(value).suffix.lower() not in {
            ".js", ".jsx", ".cjs", ".mjs", ".ts", ".tsx"
        }:
            raise ValueError("package analysis accepts package.json and JavaScript/TypeScript source files")
        return value


class PackageAnalysisRequest(BaseModel):
    """Bounded multi-file npm package analysis request."""

    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1, max_length=128)
    repository: str = Field(min_length=3, max_length=256)
    package_name: str = Field(min_length=1, max_length=214)
    package_version: str = Field(min_length=1, max_length=128)
    files: list[PackageSourceFile] = Field(min_length=1, max_length=50)
    pr_id: str | None = Field(default=None, max_length=128)
    commit_sha: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{7,64}$")
    build_id: str | None = Field(default=None, max_length=256)
    container_id: str | None = Field(default=None, max_length=256)
    persist_candidates: bool = False

    @field_validator("package_name")
    @classmethod
    def validate_package_name(cls, value: str) -> str:
        import re

        if not re.fullmatch(
            r"(?:@[a-z0-9][a-z0-9._~-]{0,213}/)?[a-z0-9][a-z0-9._~-]{0,213}",
            value,
        ):
            raise ValueError("package_name must be a valid lowercase npm-style package name")
        return value

    @field_validator("package_version")
    @classmethod
    def validate_package_version(cls, value: str) -> str:
        import re

        if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,127}", value):
            raise ValueError("package_version contains unsupported characters")
        return value

    @model_validator(mode="after")
    def validate_file_set(self):
        paths = [item.path.casefold() for item in self.files]
        if len(paths) != len(set(paths)):
            raise ValueError("package source file paths must be unique")
        manifests = [item for item in self.files if item.path == "package.json"]
        if len(manifests) != 1:
            raise ValueError("exactly one root package.json is required")
        import json
        try:
            manifest = json.loads(manifests[0].source_code)
        except json.JSONDecodeError as exc:
            raise ValueError("package.json must contain valid JSON") from exc
        if not isinstance(manifest, dict):
            raise ValueError("package.json root must be an object")
        if manifest.get("name") != self.package_name:
            raise ValueError("package.json name must match package_name")
        if manifest.get("version") != self.package_version:
            raise ValueError("package.json version must match package_version")
        total = sum(len(item.source_code.encode("utf-8")) for item in self.files)
        if total > 4 * 1024 * 1024:
            raise ValueError("package source files exceed the 4 MiB aggregate limit")
        if len(self.files) > 50:
            raise ValueError("package analysis accepts at most 50 source files")
        return self


def _extract(request: CodeAnalysisRequest):
    filename = Path(request.file_path).name.lower()
    if filename == "package.json":
        return extract_npm_manifest_graph(request.source_code, request.file_path)
    graph = extract_code_graph(
        request.source_code,
        request.file_path,
        request.language,
    )
    if filename == "setup.py":
        graph = attach_setup_py_hooks(graph, request.source_code)
    return graph


def _layer_source(language: str) -> LayerSource:
    if language == "solidity":
        return LayerSource.SOLIDITY
    if language == "python":
        return LayerSource.PYPI_PKG
    return LayerSource.NPM_PKG


def _score_graph_candidates(
    scorer: Any,
    graph: Any,
    candidates: list[Any],
    *,
    model_version: str | None,
) -> tuple[dict[tuple[str, str], float], dict[str, Any]]:
    """Run the configured trained GNN as a secondary candidate scorer."""
    if scorer is None:
        return {}, {
            "status": "disabled",
            "model_loaded": False,
            "reason": "no reviewed GRAPH_MODEL_CHECKPOINT configured",
        }
    try:
        import torch

        bundle = to_pyg_heterodata(graph)
        with torch.inference_mode():
            logits, attention = scorer(bundle.data)
            syntax_probabilities = (
                torch.sigmoid(logits["syntax"]).detach().cpu().tolist()
            )
            graph_probability = float(
                torch.sigmoid(logits["graph"]).mean().detach().cpu().item()
            )
        scored = score_sink_candidates(
            graph,
            candidates,
            bundle.node_ids_by_type.get("syntax", []),
            syntax_probabilities,
        )
        scores = {
            (graph.graph_id, item.candidate.node_id): float(item.score)
            for item in scored
        }
        attention_edge_count = 0
        for weights in attention.values():
            shape = getattr(weights, "shape", ())
            if shape:
                attention_edge_count += int(shape[0])
        return scores, {
            "status": "scored" if scores else "no_candidate_alignment",
            "model_loaded": True,
            "model_version": model_version,
            "graph_anomaly_score": graph_probability,
            "syntax_nodes_scored": len(syntax_probabilities),
            "sink_candidates_scored": len(scores),
            "attention_edges": attention_edge_count,
            "interpretation": (
                "Secondary model probability only; it is not a vulnerability verdict "
                "and does not independently create an alert."
            ),
        }
    except Exception as exc:
        # Static rule candidates remain available when optional GNN runtime
        # packages/checkpoints are absent or the graph schema is incompatible.
        return {}, {
            "status": "unavailable",
            "model_loaded": True,
            "model_version": model_version,
            "reason": type(exc).__name__,
            "interpretation": "GNN inference unavailable; no model score was emitted.",
        }


def create_app(
    model_checkpoint_path: str | None = None,
    *,
    soc_api_url: str | None = None,
    soc_candidate_write_token: str | None = None,
    api_token: str | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Chain2Wire-SOC Code Graph API",
        version="0.1.0",
        description=(
            "Tree-sitter code graph extraction and optional heterogeneous GNN scoring. "
            "Static sink rules are evidence candidates, not vulnerability verdicts."
        ),
    )
    app.state.scorer = None
    app.state.model_version = None
    app.state.soc_api_url = (
        soc_api_url if soc_api_url is not None else os.getenv("SOC_API_URL")
    )
    app.state.soc_candidate_write_token = (
        soc_candidate_write_token
        if soc_candidate_write_token is not None
        else os.getenv("SOC_CANDIDATE_WRITE_TOKEN")
    )
    raw_api_token = api_token if api_token is not None else os.getenv("GRAPH_API_TOKEN")
    configured_api_token = raw_api_token.strip() if raw_api_token and raw_api_token.strip() else None
    if configured_api_token and len(configured_api_token) > 4096:
        raise ValueError("GRAPH_API_TOKEN must not exceed 4096 characters")
    app.state.graph_api_token = configured_api_token

    checkpoint_path = model_checkpoint_path or os.getenv("GRAPH_MODEL_CHECKPOINT")
    if checkpoint_path:
        path = Path(checkpoint_path)
        if not path.is_file():
            raise RuntimeError(f"GRAPH_MODEL_CHECKPOINT does not exist: {path}")
        try:
            import torch
            from services.graph_ml.model import build_scorer_from_checkpoint

            checkpoint = torch.load(path, map_location="cpu", weights_only=False)
            scorer = build_scorer_from_checkpoint(checkpoint)
            app.state.scorer = scorer
            app.state.model_version = str(checkpoint.get("model_version", "unversioned"))
        except Exception as exc:
            raise RuntimeError(f"failed to load graph model checkpoint: {type(exc).__name__}") from exc

    @app.get("/healthz")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "graph-ml",
            "model_loaded": app.state.scorer is not None,
            "model_version": app.state.model_version,
        }

    def require_graph_api_access(
        request: Request,
        authorization: str | None,
    ) -> None:
        """Require a bearer token for remote access; otherwise allow loopback only."""
        expected = app.state.graph_api_token
        peer = request.client.host if request.client else ""
        if expected:
            scheme, separator, supplied = (authorization or "").partition(" ")
            if (
                not separator
                or scheme.lower() != "bearer"
                or not supplied.strip()
                or not hmac.compare_digest(
                    supplied.strip().encode("utf-8"),
                    expected.encode("utf-8"),
                )
            ):
                raise HTTPException(
                    status_code=401,
                    detail="valid GRAPH_API_TOKEN bearer credential required",
                )
            return
        if peer not in {"127.0.0.1", "::1", "testclient"}:
            raise HTTPException(
                status_code=503,
                detail=(
                    "remote graph analysis is disabled until GRAPH_API_TOKEN "
                    "is configured"
                ),
            )

    @app.post("/analyze/code")
    def analyze_code(
        request: CodeAnalysisRequest,
        http_request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_graph_api_access(http_request, authorization)
        try:
            graph = _extract(request)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        candidates = find_sink_candidates(graph)
        candidate_scores, gnn_result = _score_graph_candidates(
            app.state.scorer,
            graph,
            candidates,
            model_version=app.state.model_version,
        )
        persistence: dict[str, Any] = {"status": "not_requested"}
        if request.persist_candidates:
            if not candidates:
                persistence = {
                    "status": "no_candidates",
                    "inserted": 0,
                    "duplicates": 0,
                    "alerts_created": 0,
                }
            else:
                if not app.state.soc_api_url or not app.state.soc_candidate_write_token:
                    raise HTTPException(
                        status_code=503,
                        detail=(
                            "Candidate publishing was requested but SOC_API_URL or "
                            "SOC_CANDIDATE_WRITE_TOKEN is not configured."
                        ),
                    )
                try:
                    payloads = build_candidate_payloads(
                        request,
                        graph,
                        candidates,
                        source=_layer_source(graph.language).value,
                        candidate_scores=candidate_scores,
                        model_version=app.state.model_version,
                    )
                    persistence = publish_candidate_payloads(
                        app.state.soc_api_url,
                        app.state.soc_candidate_write_token,
                        payloads,
                    )
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail=str(exc)) from exc
                except RuntimeError as exc:
                    raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {
            "scenario_id": request.scenario_id,
            "graph": graph.summary(),
            "sink_candidates": [
                {
                    "rule_id": item.rule_id,
                    "sink_symbol": item.sink_symbol,
                    "category": item.category,
                    "node_id": item.node_id,
                    "file_path": item.file_path,
                    "line_start": item.line_start,
                    "evidence": item.evidence,
                    "model_scored": (graph.graph_id, item.node_id) in candidate_scores,
                    "gnn_score": candidate_scores.get((graph.graph_id, item.node_id)),
                    "model_version": app.state.model_version if (graph.graph_id, item.node_id) in candidate_scores else None,
                    "label": "static_candidate_not_a_verdict",
                }
                for item in candidates
            ],
            "gnn": gnn_result,
            "soc_candidate_persistence": persistence,
            "soc_candidate_contract": {
                "stored_record_type": "code_static_candidate",
                "model_scored": bool(candidate_scores),
                "verified": False,
                "creates_detector_alert": False,
            },
        }


    @app.post("/analyze/package")
    def analyze_package(
        request: PackageAnalysisRequest,
        http_request: Request,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        """Analyze a bounded npm package file set without installing or executing it."""
        require_graph_api_access(http_request, authorization)
        package_prefix = f"npm/{request.package_name}@{request.package_version}"
        source_by_graph_path: dict[str, str] = {}
        analysis_inputs: list[tuple[str, str]] = []
        for item in request.files:
            graph_path = f"{package_prefix}/{item.path}"
            source_by_graph_path[graph_path] = item.source_code
            analysis_inputs.append((graph_path, item.source_code))

        try:
            analyzed_files = analyze_npm_package_sources(analysis_inputs)
            candidate_scores_by_file_node: dict[tuple[str, str], float] = {}
            gnn_graph_results: list[dict[str, Any]] = []
            candidates = [
                candidate
                for item in analyzed_files
                for candidate in item.candidates
            ]
            if len(candidates) > 100:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        "package analysis produced more than 100 static candidates; "
                        "submit a smaller file set"
                    ),
                )

            payloads: list[dict[str, Any]] = []
            for item in analyzed_files:
                if not item.candidates:
                    continue
                graph = item.graph
                graph_scores, graph_gnn_result = _score_graph_candidates(
                    app.state.scorer,
                    graph,
                    item.candidates,
                    model_version=app.state.model_version,
                )
                candidate_scores_by_file_node.update({
                    (candidate.node_id, graph.graph_id): score
                    for (_graph_id, candidate_node_id), score in graph_scores.items()
                    for candidate in item.candidates
                    if candidate.node_id == candidate_node_id
                })
                gnn_graph_results.append({
                    "file_path": graph.file_path,
                    "graph_id": graph.graph_id,
                    **graph_gnn_result,
                })
                context = CodeAnalysisRequest(
                    scenario_id=request.scenario_id,
                    repository=request.repository,
                    file_path=graph.file_path,
                    source_code=source_by_graph_path[graph.file_path],
                    language=None,
                    pr_id=request.pr_id,
                    commit_sha=request.commit_sha,
                    build_id=request.build_id,
                    container_id=request.container_id,
                    alert_id=None,
                    persist_candidates=False,
                )
                payloads.extend(
                    build_candidate_payloads(
                        context,
                        graph,
                        item.candidates,
                        source=_layer_source(graph.language).value,
                        candidate_scores=graph_scores,
                        model_version=app.state.model_version,
                    )
                )
        except HTTPException:
            raise
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        if len(payloads) > 100:
            raise HTTPException(
                status_code=413,
                detail="package candidate batch exceeds the 100-record publication limit",
            )

        persistence: dict[str, Any] = {"status": "not_requested"}
        if request.persist_candidates:
            if not payloads:
                persistence = {
                    "status": "no_candidates",
                    "inserted": 0,
                    "duplicates": 0,
                    "alerts_created": 0,
                }
            else:
                if not app.state.soc_api_url or not app.state.soc_candidate_write_token:
                    raise HTTPException(
                        status_code=503,
                        detail=(
                            "Candidate publishing was requested but SOC_API_URL or "
                            "SOC_CANDIDATE_WRITE_TOKEN is not configured."
                        ),
                    )
                try:
                    persistence = publish_candidate_payloads(
                        app.state.soc_api_url,
                        app.state.soc_candidate_write_token,
                        payloads,
                    )
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail=str(exc)) from exc
                except RuntimeError as exc:
                    raise HTTPException(status_code=502, detail=str(exc)) from exc

        return {
            "scenario_id": request.scenario_id,
            "package": {
                "name": request.package_name,
                "version": request.package_version,
            },
            "files_analyzed": len(analyzed_files),
            "graph_summaries": [
                {
                    **item.graph.summary(),
                    "syntax_has_errors": item.graph.syntax_has_errors,
                    "candidate_count": len(item.candidates),
                }
                for item in analyzed_files
            ],
            "sink_candidate_count": len(candidates),
            "sink_candidates": [
                {
                    "rule_id": item.rule_id,
                    "sink_symbol": item.sink_symbol,
                    "category": item.category,
                    "node_id": item.node_id,
                    "file_path": item.file_path,
                    "line_start": item.line_start,
                    "model_scored": (item.node_id, next((graph.graph.graph_id for graph in analyzed_files if graph.graph.file_path == item.file_path), "")) in candidate_scores_by_file_node,
                    "gnn_score": candidate_scores_by_file_node.get((
                        item.node_id,
                        next((graph.graph.graph_id for graph in analyzed_files if graph.graph.file_path == item.file_path), ""),
                    )),
                    "model_version": app.state.model_version if (item.node_id, next((graph.graph.graph_id for graph in analyzed_files if graph.graph.file_path == item.file_path), "")) in candidate_scores_by_file_node else None,
                    "candidate_status": "static_candidate_not_a_verdict",
                }
                for item in candidates
            ],
            "gnn": {
                "status": "scored" if candidate_scores_by_file_node else (
                    "disabled" if app.state.scorer is None else "no_candidate_alignment"
                ),
                "graphs": gnn_graph_results,
                "model_version": app.state.model_version,
                "interpretation": "GNN probabilities are secondary context and never an independent vulnerability verdict.",
            },
            "soc_candidate_persistence": persistence,
            "soc_candidate_contract": {
                "stored_record_type": "code_static_candidate",
                "model_scored": bool(candidate_scores_by_file_node),
                "verified": False,
                "creates_detector_alert": False,
            },
        }

    @app.post("/analyze/package/archive")
    async def analyze_package_archive(
        http_request: Request,
        authorization: str | None = Header(default=None),
        scenario_id: str = Header(..., alias="X-Chain2Wire-Scenario-Id"),
        repository: str = Header(..., alias="X-Chain2Wire-Repository"),
        package_name: str = Header(..., alias="X-Chain2Wire-Package-Name"),
        package_version: str = Header(..., alias="X-Chain2Wire-Package-Version"),
        pr_id: str | None = Header(default=None, alias="X-Chain2Wire-PR-Id"),
        commit_sha: str | None = Header(default=None, alias="X-Chain2Wire-Commit-Sha"),
        build_id: str | None = Header(default=None, alias="X-Chain2Wire-Build-Id"),
        container_id: str | None = Header(default=None, alias="X-Chain2Wire-Container-Id"),
        persist_candidates: bool = Header(default=False, alias="X-Chain2Wire-Persist-Candidates"),
    ) -> dict[str, Any]:
        """Analyze a bounded npm .tgz in memory; never write or execute archive members."""
        require_graph_api_access(http_request, authorization)
        media_type = (http_request.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
        if media_type not in {"application/gzip", "application/x-gzip", "application/octet-stream"}:
            raise HTTPException(status_code=415, detail="send an npm .tgz as application/gzip or application/octet-stream")
        declared_length = http_request.headers.get("content-length")
        if declared_length:
            try:
                if int(declared_length) > 10 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="compressed npm archive exceeds the 10 MiB safety limit")
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="invalid Content-Length") from exc
        body = await http_request.body()
        try:
            archive_result = read_npm_package_archive(body)
            package_files = [
                PackageSourceFile(path=path, source_code=content.decode("utf-8", errors="strict"))
                for path, content in archive_result.files
            ]
            package_request = PackageAnalysisRequest(
                scenario_id=scenario_id,
                repository=repository,
                package_name=package_name,
                package_version=package_version,
                files=package_files,
                pr_id=pr_id,
                commit_sha=commit_sha,
                build_id=build_id,
                container_id=container_id,
                persist_candidates=persist_candidates,
            )
        except ArchiveLimitError as exc:
            raise HTTPException(status_code=413, detail=str(exc)) from exc
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="npm archive contains a source file that is not valid UTF-8") from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result = analyze_package(package_request, http_request, authorization)
        result["archive_input"] = {
            "compressed_bytes": archive_result.compressed_bytes,
            "expanded_tar_bytes": archive_result.expanded_tar_bytes,
            "members_seen": archive_result.members_seen,
            "files_retained": len(archive_result.files),
            "skipped_members": archive_result.skipped_members,
            "skipped_reasons": archive_result.skipped_reasons,
            "filesystem_extraction": False,
            "package_code_executed": False,
        }
        return result

    @app.post("/score/code", response_model=CodeSliceAlert)
    def score_code(
        request: CodeAnalysisRequest,
        http_request: Request,
        authorization: str | None = Header(default=None),
    ) -> CodeSliceAlert:
        require_graph_api_access(http_request, authorization)
        scorer = app.state.scorer
        if scorer is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "No trained heterogeneous GNN checkpoint is configured. "
                    "Run the documented graph training workflow and set GRAPH_MODEL_CHECKPOINT. "
                    "Static rule candidates are available at POST /analyze/code."
                ),
            )

        try:
            import torch
            from services.graph_ml.pyg_adapter import to_pyg_heterodata

            graph = _extract(request)
            candidates = find_sink_candidates(graph)
            if not candidates:
                raise HTTPException(status_code=422, detail="no supported sink candidate in source")
            bundle = to_pyg_heterodata(graph)
            scorer.eval()
            with torch.no_grad():
                logits, attention_weights = scorer(bundle.data)

            syntax_probabilities = (
                torch.sigmoid(logits["syntax"]).detach().cpu().tolist()
            )
            scored = score_sink_candidates(
                graph,
                candidates,
                bundle.node_ids_by_type["syntax"],
                syntax_probabilities,
            )
            if not scored:
                raise HTTPException(
                    status_code=422,
                    detail="no candidate call site maps to a trained syntax node",
                )
            winner_record = max(scored, key=lambda item: item.score)
            score = winner_record.score
            winner = winner_record.candidate
            attention_edges = attention_edges_from_pyg(bundle, attention_weights)
            sliced_code = extract_attention_guided_slice(
                graph,
                request.source_code,
                [winner.node_id],
                attention_edges,
                hops=2,
                top_k_per_hop=12,
                context_lines=1,
            )
            if not sliced_code:
                # A checkpoint with no non-empty attention relations still
                # returns local evidence around the selected sink.
                sliced_code = extract_source_slice(
                    graph,
                    request.source_code,
                    [winner.node_id],
                    hops=1,
                    context_lines=1,
                )
            return CodeSliceAlert(
                scenario_id=request.scenario_id,
                pr_id=request.pr_id,
                commit_sha=request.commit_sha,
                build_id=request.build_id,
                container_id=request.container_id,
                alert_id=request.alert_id,
                source=_layer_source(graph.language),
                repository=request.repository,
                file_path=request.file_path,
                language=graph.language,
                sink_symbol=winner.sink_symbol,
                gnn_score=score,
                sliced_code=sliced_code or winner.evidence,
                evidence_refs=[f"codegraph:{graph.graph_id}", f"rule:{winner.rule_id}"],
            )
        except HTTPException:
            raise
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Source endpoints accept up to 1,000,000 characters. 16 MiB
    # accommodates worst-case JSON escaping while bounding memory.
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=1024 * 1024,
        path_limits={
            "/analyze/code": 16 * 1024 * 1024,
            "/analyze/package": 32 * 1024 * 1024,
            "/analyze/package/archive": 12 * 1024 * 1024,
            "/score/code": 16 * 1024 * 1024,
        },
    )
    app.add_middleware(WriteRateLimitMiddleware)
    app.add_middleware(SafeRequestLoggingMiddleware)

    return app


app = create_app()
