import { NextResponse } from "next/server";

const DEFAULT_SOC_API = "http://127.0.0.1:8004";

export async function proxySoc(
  path: string,
  init?: RequestInit
): Promise<NextResponse> {
  const configuredBase = process.env.SOC_API_BASE_URL || DEFAULT_SOC_API;
  const base = /^https?:\/\//i.test(configuredBase)
    ? configuredBase
    : \`http://\${configuredBase}\`;
  const headers = new Headers(init?.headers);
  headers.set("accept", "application/json");
  if (init?.body) headers.set("content-type", "application/json");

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
  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") || "application/json"
    }
  });
}
