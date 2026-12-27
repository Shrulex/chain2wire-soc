import http from "k6/http";
import { check, sleep } from "k6";
import { Counter } from "k6/metrics";

const ingestPosts = new Counter("live_ingest_posts"); // accepted writes only
const ingestAttempts = new Counter("live_ingest_attempts");
const ingestRetries = new Counter("live_ingest_retries");
const overviewReads = new Counter("live_overview_reads");
const tokens = JSON.parse(__ENV.K6_INGEST_TOKENS_JSON || "[]");
const base = __ENV.LIVE_API_URL || "http://127.0.0.1:8010";

export const options = {
  summaryTrendStats: ["avg", "min", "med", "max", "p(90)", "p(95)", "p(99)"],
  scenarios: {
    controlled_live_ingest: {
      executor: "constant-arrival-rate",
      rate: 10,
      timeUnit: "1s",
      duration: "600s",
      // Reserve enough concurrency to absorb the bounded worker restart without dropping arrivals.
      // Preallocate enough workers for the controlled rate plus burst overlap.
      preAllocatedVUs: 150,
      maxVUs: 150,
    },
    burst_backpressure: {
      executor: "ramping-arrival-rate",
      startTime: "300s",
      startRate: 10,
      timeUnit: "1s",
      preAllocatedVUs: 150,
      maxVUs: 150,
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

if (tokens.length !== 200) {
  throw new Error("expected exactly 200 ephemeral per-VU tokens");
}

export default function () {
  const vuToken = tokens[(__VU - 1) % tokens.length];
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

  const requestOptions = {
    headers: {
      Authorization: "Bearer " + vuToken,
      "X-Source-Format": "suricata-eve-json",
      "X-Source-Name": "chain2wire-k6-controlled-load.jsonl",
      "X-Scenario-ID": "k6-load-" + __VU + "-" + __ITER,
      "Content-Type": "application/x-ndjson",
    },
    timeout: "5s",
  };

  // Retry only transient transport/broker/backpressure responses. The exact
  // payload bytes stay unchanged, so the API's content-addressed event IDs
  // make an ambiguous timeout safe to replay at the worker's idempotency gate.
  let write = null;
  for (let attempt = 0; attempt < 3; attempt += 1) {
    write = http.post(base + "/v1/telemetry", payload, requestOptions);
    ingestAttempts.add(1, { status: String(write.status) });
    if (write.status === 202 || write.status === 207) {
      ingestPosts.add(1);
      break;
    }
    const transient = write.status === 0 || write.status === 429 ||
      write.status === 500 || write.status === 502 ||
      write.status === 503 || write.status === 504;
    if (!transient || attempt === 2) break;
    ingestRetries.add(1, { status: String(write.status) });
    console.warn("Transient LIVE ingest response HTTP " + write.status + "; retry " + (attempt + 1) + "/2");
    sleep(0.25 * (attempt + 1));
  }
  check(write, {
    "LIVE telemetry accepted": (r) => r !== null && (r.status === 202 || r.status === 207),
  });

  if (__ITER % 5 === 0) {
    const read = http.get(base + "/v1/overview", {
      headers: { Authorization: "Bearer " + vuToken },
      timeout: "5s",
    });
    overviewReads.add(1);
    check(read, { "LIVE overview read": (r) => r.status === 200 });
  }
}

export function handleSummary(data) {
  return {
    "/out/k6-summary.json": JSON.stringify(data),
  };
}
