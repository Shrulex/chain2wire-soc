# Local Development and Cloud Execution Strategy

**Status:** Phase 0 operating plan  
**Decision:** Keep the laptop for source control, editing, and lightweight tests. Use separate hosted environments for GPU training and persistent integration infrastructure.

## 1. Research workload placement

| Workload | Preferred environment | Reason / boundary |
|---|---|---|
| Editing, Git, small fixtures, schema tests | Windows laptop | Lightweight; no Docker or CUDA requirement |
| Pull-request checks and CPU unit tests | GitHub Actions | Reproducible hosted CI; does not consume laptop storage |
| GNN/TCN model experiments and QLoRA trials | Colab or Kaggle GPU notebooks | Convenient temporary GPU compute; checkpoint outputs externally |
| Dataset staging and feature experiments | Kaggle datasets / cloud object storage | Avoid filling the laptop SSD; preserve manifests and checksums |
| Redpanda, Neo4j, Zeek, Anvil, multi-container integration | A dedicated Linux VM or controlled cloud host with Docker | Needs persistent services, networking, container control, and stable storage |
| Package/contract sandbox verification | Disposable isolated Linux workers on the controlled host | Requires explicit CPU/memory/PID/time limits, restricted egress, prebuilt tools, and evidence capture |
| Dashboard and API demonstration | Render or another application host | Suitable for web-facing components, not the security lab itself |

## 2. Colab and Kaggle boundaries

Colab is suitable for notebook-oriented ML experiments. Its resource availability and usage limits vary; free sessions have a maximum lifetime of up to 12 hours depending on availability and usage. It is not a dependable always-on service host. Save checkpoints, configurations, logs, and metrics to durable storage during the run.

Kaggle Notebooks provide remote notebook compute and optional GPU accelerators, but GPU availability can be queued during busy periods and notebook sessions have execution limits. Use it for reproducible experiments, not as the long-running SOC control plane.

Neither notebook platform is the default location for privileged Docker-in-Docker, persistent Redpanda/Neo4j services, continuous Zeek capture, or an exposed sandbox API. Do not treat a notebook VM as a hardened production sandbox.

Official references:
- [Colab FAQ — resource limits and runtimes](https://research.google.com/colaboratory/faq.html)
- [Kaggle Notebooks — execution environment](https://www.kaggle.com/docs/notebooks)

## 3. Dedicated integration host

When M1 integration begins, provision a Linux VM or other controlled host that can run Docker Compose and persist volumes. Select the VM size only after measuring the actual service set; do not assume a free tier can sustain the entire stack.

The integration host must:
- use a dedicated project identity and no personal credentials in fixtures;
- keep Docker daemon access away from application and untrusted worker containers;
- run workers as non-root with restricted capabilities and resource limits;
- use disposable workers and a controlled sinkhole network for authorized scenarios;
- retain logs and data only in designated persistent paths;
- expose only authenticated dashboard/API endpoints, never worker control sockets.

## 4. Web deployment

A hosted web service can demonstrate the dashboard and selected APIs. The dashboard should read from a deliberately limited demo API or sanitized evidence store. Do not expose Redpanda, Neo4j, Anvil, the Docker API, packet capture, or sandbox execution to the public internet.

Free web tiers may sleep, restart, or lack persistent disks. Use durable external storage for demonstration artifacts and choose paid persistent infrastructure only when the project requirements justify it.

Reference: [Render free service limitations](https://render.com/docs/free).

## 5. Reproducibility and artifact discipline

For every notebook or cloud run, record:
- provider, runtime type, CPU/GPU model, RAM, runtime date, and relevant software versions;
- repository commit SHA, dataset version and hashes, config file, random seeds;
- exact command/notebook cell sequence, stdout/stderr logs, metrics, and checkpoint artifact references;
- interruption, quota, OOM, timeout, and data-transfer failures.

Never report a cloud experiment as reproducible unless the configuration, inputs, code commit, and outputs have been retained. Store only licensed, approved datasets and synthetic/authorized attack fixtures.

## 6. Current go/no-go

- Phase 0 documentation, schema work, and hosted CI: **GO**.
- Model experimentation on a temporary notebook GPU: **GO**, after dataset protocol and small-run checks are ready.
- Full Docker/telemetry/sandbox lab on the current laptop: **NO-GO for now**, due to limited free SSD space and no Docker Desktop.
- Full lab on Colab/Kaggle notebook sessions: **NO-GO as the primary host**; use a dedicated controlled Linux host instead.
- Dashboard deployment: **defer until API and evidence contracts are implemented**.
