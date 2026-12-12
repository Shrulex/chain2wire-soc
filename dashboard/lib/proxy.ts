import { NextResponse } from "next/server";

const DEFAULT_SOC_API = "http://127.0.0.1:8004";

export async function proxySoc(
  path: string,
  init?: RequestInit
): Promise<NextResponse> {
  const configuredBase = process.env.SOC_API_BASE_URL || DEFAULT_SOC_API;
  const base = /^https?:\/\//i.test(configuredBase)
    ? configuredBase
    : "http://" + configuredBase;
  const headers = new Headers(init?.headers);
  // Always let the SOC API mint its own ID. Never accept a caller-provided
  // X-Request-ID as the backend correlation identity.
  headers.delete("x-request-id");
  headers.set("accept", "application/json");
  if (init?.body && !headers.has("content-type")) headers.set("content-type", "application/json");
  // Keep SOC service credentials on the server side. Read routes may use a
  // separate token; mutating routes always use the write token.
  const method = (init?.method || "GET").toUpperCase();
  const socToken = method === "GET" || method === "HEAD"
    ? (process.env.SOC_API_READ_TOKEN || process.env.SOC_API_TOKEN)
    : process.env.SOC_API_TOKEN;
  if (socToken && !headers.has("authorization")) {
    headers.set("authorization", "Bearer " + socToken);
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${base.replace(/\/$/, "")}${path}`, {
      ...init,
      headers,
      cache: "no-store"
    });
  } catch {
    return NextResponse.json(
      { detail: "SOC API is unavailable. Check the configured SOC_API_BASE_URL and backend health." },
      { status: 503 }
    );
  }

  const body = await upstream.text();
  const responseHeaders = new Headers({
    "content-type": upstream.headers.get("content-type") || "application/json"
  });
  const upstreamRequestId = upstream.headers.get("x-request-id") || "";
  if (/^[0-9a-f]{32}$/i.test(upstreamRequestId)) {
    responseHeaders.set("x-request-id", upstreamRequestId);
  }
  return new NextResponse(body, {
    status: upstream.status,
    headers: responseHeaders
  });
}
