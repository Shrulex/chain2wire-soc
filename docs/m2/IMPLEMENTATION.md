# M2 Implementation Notes — Code Graph and QLoRA

**Status:** implementation and CPU/parser tests in progress; model training is not yet performed.  
**Research scope:** AST/CFG/DFG and install-hook extraction, Slither SSA enrichment, heterogeneous GNN scorer, and optional QLoRA code auditor.

## 1. Zero-purchase boundary

The default graph extraction and API path uses Python, FastAPI, SQLite-independent in-memory graph structures, and Tree-sitter. It requires no GPU, Docker, model weights, dataset downloads, or paid service.

Optional extras are separated to prevent accidental large installs:
- `graph`: pinned Tree-sitter language pack.
- `gnn`: PyTorch, PyTorch Geometric, and scikit-learn.
- `llm`: Transformers, PEFT, bitsandbytes, and Accelerate.
- `solidity`: Slither analyzer. A compatible `solc` compiler must also be available for Solidity IR extraction.

Do not install the GNN/LLM extras on the current Windows laptop. Install them only in a temporary free notebook runtime if that environment has sufficient capacity.

## 2. CPU extraction quickstart

Python 3.11+:

```powershell
python -m pip install -e ".[dev,graph,service]"
python -m pytest -q
```

Extract a single source file to a JSON graph without executing it:

```powershell
python -m services.graph_ml.cli extract --file .\src\worker.py --output .\artifacts\worker.graph.json
```

Supported source suffixes: JavaScript/JSX, TypeScript/TSX, Python, and Solidity. `package.json` is handled by the npm lifecycle-hook extractor.

## 3. Typed heterogeneous graph

Node stores:
- `syntax`: Tree-sitter named syntax nodes with kind, source span, and bounded source excerpt.
- `symbol`: identifier and Slither SSA operand occurrences.
- `call`: explicit function/method call sites.
- `hook`: npm lifecycle hooks and Python setup/install hook indicators.

Relations include:
- AST `contains`;
- sequential-block `cfg_next`;
- conservative same-file `data_dep`;
- `defines` / `reads`;
- `contains_call` / `targets`;
- `executes` / `declares` for hook evidence;
- `slither_reads`, `slither_defines`, and `slither_data_dep` for normalized Slither SSA records.

The PyG adapter creates an actual `HeteroData` object with separate node and edge stores. The model's first stage runs R-GCN with relation IDs preserved during homogeneous tensorization. The second stage applies a distinct GATv2 attention convolution for each declared edge type. The relation-specific attention weights are returned for later slice inspection.

## 4. Important extraction limitations

Do not describe the current generic extractor as a complete compiler CFG or SSA engine:
- Tree-sitter AST parent/child structure is parser-derived.
- `cfg_next` currently captures sequential sibling statements only. Branch joins, loop back-edges, exceptions, and interprocedural control flow are not reconstructed.
- `data_dep` currently uses a last-definition-per-name approximation within a file. It does not resolve lexical scopes, aliases, pointers, or interprocedural flow.
- Python `setup.py` detection is a non-executing lexical indicator pass.
- npm lifecycle commands are recorded as evidence only; they are never run.
- Static sink rules return candidates, not vulnerability verdicts.
- Slither's Python API bridge converts its IR read/write operands into separate SSA graph edges. It is an optional enrichment and requires a compatible local compiler toolchain.

Every graph records warnings describing the approximate CFG/DFG semantics. Later parser- and language-specific passes must improve these approximations and have their own tests.

## 5. API

Run locally on loopback:

```powershell
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8002
```

Routes:
- `GET /healthz` — reports whether a trained checkpoint was loaded.
- `POST /analyze/code` — returns graph metadata and conservative rule-based sink candidates. It does not return a model score or vulnerability verdict.
- `POST /score/code` — returns the shared `CodeSliceAlert` contract only after a trained GNN checkpoint is configured. Without a checkpoint it returns HTTP 503; it does not substitute heuristic scores for `gnn_score`.

Configure a checkpoint only after training and validation:

```powershell
$env:GRAPH_MODEL_CHECKPOINT = "artifacts/graph-ml/best.pt"
uvicorn services.graph_ml.main:app --host 127.0.0.1 --port 8002
```

Do not expose this development API publicly without authentication, request limits, and deployment hardening.

## 6. Graph training data protocol

Each JSONL row is one file graph:

```json
{
  "group_id": "repository-or-package-identity",
  "split": "train",
  "dataset_id": "dataset-release-and-label-protocol",
  "graph": { "graph_id": "cg-...", "file_path": "src/example.py", "language": "python", "source_sha256": "...", "extractor_version": "0.1.0", "nodes": [], "edges": [], "syntax_has_errors": false, "warnings": [] },
  "labels": { "cg-...-n000012": 1 }
}
```

Only syntax node IDs may be labeled. Use 1 for a source-verified vulnerable/suspicious sink according to the approved label protocol and 0 for a reviewed negative example. Do not label a sample positive because a rule fired. Record evidence and provenance outside this compact schema in the dataset manifest.

Required split values are `train`, `validation`, and `test`. `group_id` must be disjoint across all three splits; use package/repository/contract identity and deduplicate forks/versions before splitting. The loader rejects group leakage and missing splits.

After approved labeled graphs are prepared:

```powershell
python -m pip install -e ".[gnn]"
python -m services.graph_ml.train_gnn --dataset .\data\code_graphs.jsonl --output .\artifacts\graph-ml\best.pt --seed 42
```

The runner uses class-weighted BCE, seeds Python/PyTorch, selects the checkpoint on validation average precision, evaluates the held-out test split once, and writes a metrics JSON beside the checkpoint. These metrics must be copied into the experiment log with the dataset hash and commit SHA. No metrics are currently available.

## 7. QLoRA training data and execution

Each QLoRA JSONL row contains `group_id`, `split`, `instruction`, `input` (source code treated as untrusted data), and `output` (JSON matching `CodeAuditOutput`). Group identities must not cross train/validation/test.

Output schema:
- `hypothesis`
- `severity` (critical/high/medium/low/info/unknown)
- `confidence` (0–1)
- `evidence` (file path, line range, explanation)
- `foundry_poc_template` (optional template text; never executed by the model)
- `limitations`

Validate a curated dataset on CPU without loading model weights:

```powershell
python -m services.graph_ml.train_qlora --dataset .\data\qlora_audit.jsonl --validate-only
```

Only a free CUDA notebook session should attempt the 4-bit QLoRA run:

```bash
python -m pip install -e ".[llm]"
python -m services.graph_ml.train_qlora --dataset /kaggle/input/approved-audit/qlora_audit.jsonl --output /kaggle/working/chain2wire-qlora --seed 42
```

The script uses NF4 4-bit quantization, double quantization, fp16 compute, gradient checkpointing, and LoRA adapters. This is a configuration path, not a promise that a 7B run will fit every free GPU session. A failed quota/OOM/interruption must be logged. Save adapters and runtime metadata to durable notebook output before session expiry.

To perform inference, use `services.graph_ml.audit`; generated JSON is parsed and validated against the strict output model. Model text is untrusted and never executed.

## 8. Charter targets — not achieved results

The original charter checkpoint targets remain:
- convert npm/Python/Solidity files into valid heterogeneous graphs in under 1.5 seconds per file;
- achieve at least 0.90 PR-AUC on held-out SmartBugs/npm splits;
- reduce average LLM input tokens by at least 80% using attention-guided slices;
- serve a 4-bit QLoRA Qwen2.5-Coder-7B-Instruct adapter within the charter's VRAM target and produce valid JSON.

These are targets only. No training corpus has been acquired or approved, no GNN has been trained, no QLoRA adapter has been produced, and no target has been measured.

## 9. M2 acceptance checklist

- [x] Tree-sitter source extraction for JavaScript/TypeScript, Python, and Solidity.
- [x] Typed syntax/symbol/call/hook intermediate graph.
- [x] Non-executing npm and Python install-hook indicators.
- [x] Conservative sequential CFG and intrafile data-dependency edges, with limitations recorded.
- [x] Normalized Slither SSA read/write enrichment bridge.
- [x] PyG HeteroData adapter and relation-specific R-GCN/GATv2 model implementation.
- [x] Attention-guided k-hop source slice utility.
- [x] FastAPI /analyze/code route and fail-closed /score/code contract; sink candidate scores are mapped to syntax-node logits used by the training labels.
- [x] Group-disjoint data validators and optional GNN/QLoRA training scripts.
- [x] Hosted GitHub Actions run #23 at the latest PR head: 65 passed, 1 skipped (optional PyG forward test); both Compose profile configuration checks passed.
- [ ] Optional PyG model forward/backprop executes in a compatible environment (skipped in CI because Torch is not installed).
- [ ] Real Slither SSA extraction is run against a verified Solidity fixture.
- [ ] Labeled dataset manifest approved and graph labels audited.
- [ ] GNN trained; checkpoint and held-out metrics registered.
- [ ] QLoRA adapter trained in a no-cost GPU session and JSON outputs validated.

M2 remains in progress until the remaining unchecked evaluation and model-training evidence exists.
