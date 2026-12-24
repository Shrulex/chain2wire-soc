import http from "k6/http";
import { check } from "k6";
import { Counter } from "k6/metrics";
import exec from "k6/execution";

const ingestPosts = new Counter("live_ingest_posts");
const overviewReads = new Counter("live_overview_reads");
const ingestStatuses = new Counter("live_ingest_status");
const overviewStatuses = new Counter("live_overview_status");
const tokens = JSON.parse(__ENV.K6_INGEST_TOKENS_JSON || "[]");
const base = __ENV.LIVE_API_URL || "http://127.0.0.1:8010";

export const options = {
  scenarios: {
    controlled_live_ingest: {
      executor: "constant-arrival-rate",
      rate: 10,
      timeUnit: "1s",
      duration: "600s",
      preAllocatedVUs: 10,
      maxVUs: 10,
    },
    burst_backpressure: {
      executor: "ramping-arrival-rate",
      startTime: "300s",
      startRate: 10,
      timeUnit: "1s",
      preAllocatedVUs: 20,
      maxVUs: 30,
      stages: [
        { duration: "60s", target: 50 },
        { duration: "60s", target: 10 },
      ],
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.001"],
    http_req_duration: ["p(95)<1500", "p(99)<3000"],
    checks: ["rate>0.999"],
  },
};

if (tokens.length !== 40) {
  throw new Error("expected exactly 40 ephemeral per-VU tokens");
}

export default function () {
  const vuToken = tokens[(exec.vu.idInTest - 1) % tokens.length];
  const now = Date.now();
  const flowId = 700000000 + (__VU * 1000000) + __ITER;
  const payload = JSON.stringify({
    timestamp: new Date(now).toISOString(),
    event_type: "alert",
    src_ip: "192.0.2.10",
    src_port: 40000 + __VU,
    dest_ip: "198.51.100.20",
    dest_port: 443,
    proto: "TCP",
    flow_id: flowId,
    alert: {
      signature: "Chain2Wire controlled k6 load fixture",
      category: "Potentially Bad Traffic",
      severity: 1,
    },
    app_proto: "tls",
  }) + "\n";

  const write = http.post(base + "/v1/telemetry", payload, {
    headers: {
      Authorization: "Bearer " + vuToken,
      "X-Source-Format": "suricata-eve-json",
      "X-Source-Name": "chain2wire-k6-controlled-load.jsonl",
      "X-Scenario-ID": "k6-load-" + __VU + "-" + __ITER,
      "Content-Type": "application/x-ndjson",
    },
    timeout: "5s",
  });
  ingestPosts.add(1);
  ingestStatuses.add(1, { status: String(write.status) });
  if (write.status >= 400 && __ITER === 0) {
    console.error(JSON.stringify({ kind: "ingest_error_sample", status: write.status, body: String(write.body).slice(0, 240), vu: exec.vu.idInTest }));
  }
  check(write, {
    "LIVE telemetry accepted": (r) => r.status === 202 || r.status === 207,
  });

  if (__ITER % 5 === 0) {
    const read = http.get(base + "/v1/overview", {
      headers: { Authorization: "Bearer " + vuToken },
      timeout: "5s",
    });
    overviewReads.add(1);
    overviewStatuses.add(1, { status: String(read.status) });
    if (read.status >= 400 && __ITER === 0) {
      console.error(JSON.stringify({ kind: "overview_error_sample", status: read.status, body: String(read.body).slice(0, 240), vu: exec.vu.idInTest }));
    }
    check(read, { "LIVE overview read": (r) => r.status === 200 });
  }
}

export function handleSummary(data) {
  return {
    "/out/k6-summary.json": JSON.stringify(data),
  };
}
