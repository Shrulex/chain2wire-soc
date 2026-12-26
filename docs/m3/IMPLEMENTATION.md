# M3 Implementation Notes — Encrypted Flow and Guarded Adaptation

**Status:** CPU/parser and API foundation implemented; model execution and research experiments remain unverified.  
**Version:** feature schema 0.1.0; scoring model version 0.2.0 is reserved for a trained session-context checkpoint.

## 1. Scope and zero-purchase boundary

M3 converts packet metadata from approved classic-PCAP captures into fixed-size encrypted-flow windows, prepares host-interaction graphs, and provides the model/training/API path for a TCN + GraphSAGE detector.

The default path uses Python and the standard library. Parser, feature, dataset, API-validation, drift-gate, and topology tests run in GitHub Actions without Docker or a GPU. PyTorch, PyTorch Geometric, and River are optional. Do not install these heavy dependencies on the constrained Windows laptop.

No data corpus has been acquired, no source labels have been audited, and no GNN has been trained. Free Colab/Kaggle GPU sessions may be used for small, bounded experiments only after an approved dataset exists. They are optional, not an infrastructure dependency. Save notebook outputs and runtime metadata to durable project storage before the session ends.

## 2. PCAP ingestion and privacy

The initial parser supports:
- classic PCAP, Ethernet link type;
- IPv4 and IPv6;
- TCP and UDP transport headers;
- stacked VLAN/QinQ tags;
- common IPv6 extension headers.

It rejects PCAP-NG and non-Ethernet link types. Fragmented IP packets are skipped and counted; malformed records and unsupported transport protocols have separate counters. Declared IPv4/IPv6 lengths are checked against the PCAP record's original frame length.

The parser derives packet timestamp, source/destination IP and ports, transport protocol, and IP packet length. It does not decode or persist application payload bytes. The extraction CLI writes only derived flow-window JSONL and a manifest containing the original PCAP SHA-256, file size, feature version, packet counters, and protocol policy.

This is a metadata-only feature pipeline, not TLS decryption, application inspection, or malware execution. The parser still reads each captured frame into a bounded in-memory byte buffer to inspect headers; payload bytes are not emitted as features or written to disk by this service.

## 3. Flow identity and packet windows

Packets are grouped bidirectionally by capture ID and transport 5-tuple. The initial implementation treats a given 5-tuple as one flow for the entire capture. It does not yet split a reused tuple into multiple TCP connections or UDP timeout sessions. This limitation must be considered when selecting captures and grouping labels.

Windows default to 64 packets with stride 32 and contain:
- signed log packet-size channel (direction is encoded by the sign);
- log inter-arrival time in milliseconds;
- explicit direction channel;
- mask for real packets versus zero-padding;
- summary statistics (counts, bytes, rates, duration, packet-size and IAT summaries).

The first observed source endpoint defines positive direction. Windows have stable IDs derived from the capture, flow, sequence index, and timestamps. Repeated extraction of the same input is deterministic.

## 4. Protocol semantics

Transport and application protocol are separate dimensions:
- transport: TCP, QUIC, UDP, or UNKNOWN;
- application: DoH, HTTP/3, HTTP/2, HTTPS, DNS, or UNKNOWN.

A UDP/443 tuple is not enough to label QUIC. TCP/443 is not enough to label DoH. Protocol annotations must come from a trusted dissector or the approved dataset's original labels. The feature extractor does not infer application protocol from port numbers.

## 5. Dataset admission and leakage control

Every JSONL training row includes:
- outer `group_id`, `split`, `dataset_id`, and binary `target_label`;
- the full serialized flow window, including original source label and feature metadata.

Train/validation/test groups must be disjoint. Group IDs represent the capture/session unit that must not cross split boundaries. Each group is kept together as one training/evaluation batch so that its flows can share a host topology. The loader rejects invalid target labels, non-finite feature values, inconsistent masks, missing splits, group leakage, mixed dataset identifiers within a group, and inconsistent sequence lengths.

Preserve the dataset's original multi-class or textual label in `source_label`; map it to binary 0/1 only through a documented label policy. Never create malicious ground truth from unusual or unlabeled flows. Record license, source URL, acquisition date, archive version/hash, class counts, label mapping, feature version, and capture/session split method in `docs/research/DATASET_MANIFEST.md` before admitting data.

CESNET-QUIC22 may be used as benign/background QUIC data and for chronological drift analysis only where its source labels support that interpretation. It is not malicious exfiltration ground truth. DoH attack examples require a separately sourced, label-audited corpus or controlled synthetic fixtures with explicit scenario labels.

## 6. Session-context model

The optional detector fuses:
1. a causal temporal convolution encoder over the three packet-sequence channels;
2. a GraphSAGE encoder over host-interaction node features;
3. source, destination, and absolute-difference host embeddings for each scored flow;
4. a binary anomaly logit.

Host features are outgoing/incoming bytes and flow counts, unique peers/ports, mean flow duration, and mean packets per second.

Training groups all windows sharing one session `group_id` into a single model batch. The host graph is built across the group's unique flow IDs, allowing a flow to receive host-context embeddings from other flows in the same group. Overlapping windows of the same flow remain separate temporal examples but do not inflate topology flow/byte counts. The graph maps every window back to its source/destination host indices.

A single-window inference request can only construct a two-endpoint graph. For cross-flow context, use `POST /score/windows` with at least two windows from the same non-empty session group and scenario. Do not compare scores produced with different context sizes as if they were identical inputs.

## 7. Drift monitoring and test-time adaptation

- River `KSWIN` is an optional per-feature drift detector. It has a warm-up gate and emits drift evidence only; drift is not a malicious label.
- `GatedFeatureAdapter` is a bounded feature-statistics baseline. It updates only when drift is detected, an independent anomaly score is below its threshold, and an analyst has explicitly confirmed the sample is benign.
- `BatchNormTentAdapter` is optional PyTorch TENT. Only BatchNorm affine parameters are trainable; running-stat buffers are frozen. Model, optimizer, and feature-gate state are restored if adaptation fails or produces non-finite output.

No drift-rate, detection-delay, adaptation-count, false-positive, or attack-recall result has been measured. The optional Torch and River execution tests are skipped on the lightweight CPU CI runner when those packages are absent.

### LIVE persistence boundary (PostgreSQL quarantine)

The authenticated LIVE service uses `services/live/tta_quarantine.py` and the PostgreSQL tables introduced by migration `0007_live_tta_quarantine.sql`. Its HTTP review path derives reviewer identity and role from a verified, non-revoked LIVE JWT principal; it does not accept the local SQLite adapter's caller-supplied `reviewer_authorized` flag or reviewer ID. A candidate must reference an already-persisted LIVE `flow_alert`, carry an observed drift signal, and match the anomaly score stored in that source event. Staging never updates the adaptation state; an authorized Analyst/Admin review is required, and model-state change plus audit entry commit atomically.

This durable LIVE quarantine is a control-plane capability, **not yet a wire-model scoring integration**. `services/wire_ml/main.py` continues to score the TCN+GraphSAGE checkpoint using its trained input contract and emits `tta_adapted=false`. The persisted TTA transform is not applied to sequence tensors, host-graph features, or model logits. Do not connect it by guessing a feature order or supplying an arbitrary `LIVE_TTA_INITIAL_MEAN`: the model checkpoint currently has no validated train-time normalization contract for that transform. Integration remains blocked until an admitted dataset, frozen feature/preprocessing schema, checkpoint metadata and parity tests define the exact transform placement. The legacy SQLite quarantine/adapter remains a local research harness and is not the LIVE authorization boundary.

## 8. API

Run the service on loopback after installing the lightweight extras:

```powershell
python -m pip install -e ".[dev,graph,service]"
uvicorn services.wire_ml.main:app --host 127.0.0.1 --port 8003
```

Routes:
- `GET /healthz`: reports whether a trained checkpoint is loaded.
- `POST /analyze/window`: validates and summarizes one flow window; never manufactures a model score.
- `POST /score/window`: scores one window with only its endpoint pair as graph context.
- `POST /score/windows`: scores a group of windows with shared session topology.

Both scoring routes return HTTP 503 until `WIRE_MODEL_CHECKPOINT` points to a real trained checkpoint. The model version is read from checkpoint metadata. The API validates IP addresses, finite numeric features, channel lengths, packet counts, masks, direction values, and session-batch consistency.

Do not expose the development API publicly without authentication, request-size limits, rate limits, and deployment hardening.

## 9. Extraction and training commands

Extract metadata-only windows and a hash manifest:

```bash
python -m services.wire_ml.cli extract \
  --pcap /path/to/approved-capture.pcap \
  --capture-id capture-001 \
  --scenario-id scenario-001 \
  --output artifacts/wire-ml/capture-001.jsonl \
  --annotations /path/to/audited-flow-annotations.json
```

For an approved, group-disjoint dataset, validate and train in a free notebook runtime:

```bash
python -m pip install -e ".[gnn]"
python -m services.wire_ml.train \
  --dataset /path/to/approved-flow-windows.jsonl \
  --output /path/to/output/best.pt \
  --epochs 20 --seed 42
```

The runner selects checkpoints by validation average precision, then evaluates the locked test split once. It stores dataset SHA-256, seed, runtime device, validation history, raw test labels/scores, and held-out average precision in a metrics JSON. These outputs must be copied into the experiment registry with the exact repository commit and runtime metadata. Do not tune on the final test split.

## 10. Planned evaluation — not executed

| Experiment | Comparison | Primary evidence |
|---|---|---|
| Temporal + topology detector | TCN + GraphSAGE vs flow-summary and TCN-only baselines | Average precision, AUROC, false-positive rate, per-family recall |
| Drift monitor | KSWIN vs no drift detector on stationary benign and controlled shifted segments | False-alarm rate, detection delay, warm-up behavior |
| Test-time adaptation | Frozen model vs feature-stat calibration vs gated BatchNorm TENT | Benign FP change, attack recall after drift, adaptation/rollback counts |

Use capture/session-disjoint splits and a chronological holdout. Prevent overlapping windows from the same session appearing in different splits. Record multiple seeds where free compute permits. Retain raw predictions and calibration curves. All charter targets remain targets until measured.

## 11. Current limitations and acceptance boundary

- No traffic corpus or label mapping has been approved or acquired.
- The 5-tuple flow grouping does not split repeated sessions that reuse a tuple within one capture.
- PCAP-NG, non-Ethernet link types, fragmented packets, and non-TCP/UDP transports are not supported in this initial version.
- Application protocols require explicit annotation; no DoH/HTTP3/QUIC inference is performed from ports alone.
- The current PCAP parser reads each bounded captured frame into memory to inspect headers, though payload bytes are not decoded, emitted, or persisted.
- PyTorch/PyG forward/backprop and River KSWIN tests are optional and not executed by the lightweight CPU CI runner unless those extras are available.
- No model training, checkpoint, performance metric, drift result, or TTA gain exists yet.
- No live capture, Docker service, paid cloud VM, or external managed service is required for the CPU/mock path.

M3 must remain **in progress** until an audited dataset is admitted, the optional model forward/backprop path is exercised in an available free runtime, real model training and locked test evaluation are recorded, and the drift/TTA ablations are performed. Passing CPU CI proves the parser and supporting contracts, not research effectiveness.
