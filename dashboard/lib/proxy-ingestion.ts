import { NextResponse } from "next/server";

const LOCAL_DEV_TOKEN = "chain2wire-local-development-only";
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

function upstreamConfiguration() {
  const configuredBase = process.env.INGEST_API_BASE_URL;
  const base = configuredBase || (process.env.NODE_ENV === "development"
    ? "http://127.0.0.1:8001"
    : "");
  if (!base) {
    return { error: NextResponse.json(
      { detail: "Telemetry import is disabled in this hosted read-only deployment. Run the local ingestion service to import files." },
      { status: 503 }
    ) };
  }
  if (!/^https?:\/\//i.test(base)) {
    return { error: NextResponse.json(
      { detail: "INGEST_API_BASE_URL must be an absolute HTTP or HTTPS URL." },
      { status: 500 }
    ) };
  }
  const token = process.env.INGEST_API_TOKEN
    || (process.env.NODE_ENV === "development" ? LOCAL_DEV_TOKEN : "");
  return { base: base.replace(/\/$/, ""), token };
}

export async function proxyIngestion(path: string, init?: RequestInit): Promise<NextResponse> {
  const config = upstreamConfiguration();
  if ("error" in config && config.error) return config.error;
  if (!("base" in config)) {
    return NextResponse.json({ detail: "Ingestion proxy configuration is incomplete." }, { status: 500 });
  }
  const headers = new Headers(init?.headers);
  headers.set("accept", "application/json");
  if (config.token) headers.set("authorization", "Bearer " + config.token);

  let upstream: Response;
  try {
    upstream = await fetch(config.base + path, {
      ...init,
      headers,
      cache: "no-store"
    });
  } catch {
    return NextResponse.json(
      { detail: "Local ingestion API is unavailable. Start the ingestion service and check INGEST_API_BASE_URL." },
      { status: 503 }
    );
  }
  const raw = await upstream.text();
  return new NextResponse(raw, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") || "application/json",
      "cache-control": "no-store"
    }
  });
}

export { MAX_UPLOAD_BYTES };
