import { NextResponse } from "next/server";
import { isLiveUiSecretConfigured, matchesLiveUiBearer } from "@/lib/live-auth";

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
  const configured = (
    process.env.DEMO_SOC_API_BASE_URL
    || process.env.SOC_API_BASE_URL
    || process.env.SOC_API_BASE_URL
  )?.trim();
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

function authorizeDemoUi(request: Request): NextResponse | null {
  const uiToken = process.env.DEMO_UI_ACCESS_TOKEN;
  if (!isLiveUiSecretConfigured(uiToken)) {
    return privateJson("Interactive DEMO dashboard is not configured in this environment.", 503);
  }
  if (!matchesLiveUiBearer(request.headers.get("authorization"), uiToken)) {
    return privateJson("A valid DEMO dashboard access token is required.", 401);
  }
  return null;
}

export async function proxyDemo(
  request: Request,
  path: string,
  method: "GET" | "POST",
  upstreamTokenName: "DEMO_READ_TOKEN" | "DEMO_OPERATOR_TOKEN" | "DEMO_RESET_TOKEN",
): Promise<NextResponse> {
  const denied = authorizeDemoUi(request);
  if (denied) return denied;

  const base = configuredBase();
  const upstreamToken = process.env[upstreamTokenName];
  if (!base || !isLiveUiSecretConfigured(upstreamToken)) {
    return privateJson("DEMO API credentials or local/HTTPS API URL are not configured.", 503);
  }

  let upstream: Response;
  try {
    upstream = await fetch(new URL(path, base), {
      method,
      headers: {
        accept: "application/json",
        authorization: "Bearer " + upstreamToken,
        ...(method === "POST" ? { "content-type": "application/json" } : {}),
      },
      ...(method === "POST" ? { body: "{}" } : {}),
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
  } catch {
    return privateJson("DEMO processing API is unavailable. Check the broker and worker.", 503);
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
