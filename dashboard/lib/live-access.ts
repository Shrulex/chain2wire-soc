import { NextResponse } from "next/server";

function privateJson(detail: string, status: number): NextResponse {
  return NextResponse.json(
    { detail },
    {
      status,
      headers: {
        "Cache-Control": "private, no-store, max-age=0",
        Vary: "Authorization",
      },
    },
  );
}

function configuredBase(): URL | null {
  const configured = process.env.LIVE_SOC_API_BASE_URL?.trim();
  if (!configured) return null;
  try {
    const base = new URL(configured);
    const local = new Set(["localhost", "127.0.0.1", "[::1]"]);
    if (!["http:", "https:"].includes(base.protocol)) return null;
    if (base.protocol !== "https:" && !local.has(base.hostname)) return null;
    return base;
  } catch {
    return null;
  }
}

export async function proxyLiveRead(\n  request: Request,\n  path: string,\n  method: "GET" | "PATCH" = "GET",\n): Promise<NextResponse> {
  const authorization = request.headers.get("authorization") || "";
  if (!/^Bearer [A-Za-z0-9._~-]{40,16384}$/.test(authorization)) {
    return privateJson("A valid operator JWT is required.", 401);
  }

  const base = configuredBase();
  if (!base) {
    return privateJson("LIVE backend URL is not configured or is not HTTPS.", 503);
  }

  let upstream: Response;
  try {
    let body: string | undefined;
    if (method === "PATCH") {
      const parsed = await request.json();
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return privateJson("Case update body must be a JSON object.", 422);
      }
      const keys = Object.keys(parsed as Record<string, unknown>);
      if (keys.some((key) => !["case_status", "assigned_to"].includes(key))) {
        return privateJson("Unsupported case update field.", 422);
      }
      body = JSON.stringify(parsed);
    }
    upstream = await fetch(new URL(path, base), {
      method,
      headers: {
        accept: "application/json",
        authorization,
        ...(method === "PATCH" ? { "content-type": "application/json" } : {}),
      },
      ...(body !== undefined ? { body } : {}),
      cache: "no-store",
      signal: AbortSignal.timeout(8_000),
    });
  } catch {
    return privateJson("LIVE backend is unavailable. Check its health and network access.", 503);
  }

  const body = await upstream.text();
  return new NextResponse(body, {
    status: upstream.status,
    headers: {
      "content-type": upstream.headers.get("content-type") || "application/json",
      "Cache-Control": "private, no-store, max-age=0",
      Vary: "Authorization",
    },
  });
}
