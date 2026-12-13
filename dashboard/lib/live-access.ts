import { NextResponse } from "next/server";
import { isLiveUiSecretConfigured, matchesLiveUiBearer } from "@/lib/live-auth";

function privateJson(detail: string, status: number): NextResponse {
  return NextResponse.json(
    { detail },
    {
      status,
      headers: {
        "Cache-Control": "private, no-store, max-age=0",
        "Vary": "Authorization",
      },
    },
  );
}

export async function proxyLiveRead(request: Request, path: string): Promise<NextResponse> {
  const uiToken = process.env.LIVE_UI_ACCESS_TOKEN;
  const apiToken = process.env.LIVE_READ_TOKEN;
  const configuredBase = process.env.LIVE_SOC_API_BASE_URL?.trim();

  if (
    !isLiveUiSecretConfigured(uiToken)
    || !isLiveUiSecretConfigured(apiToken)
    || !configuredBase
  ) {
    return privateJson("LIVE dashboard is not configured in this environment.", 503);
  }
  if (!matchesLiveUiBearer(request.headers.get("authorization"), uiToken)) {
    return privateJson("A valid LIVE dashboard access token is required.", 401);
  }

  let base: URL;
  try {
    base = new URL(configuredBase);
  } catch {
    return privateJson("LIVE backend URL is invalid.", 503);
  }
  const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
  if (
    !["https:", "http:"].includes(base.protocol)
    || (base.protocol !== "https:" && !localHosts.has(base.hostname))
  ) {
    return privateJson("LIVE backend must use HTTPS outside the local development host.", 503);
  }

  let upstream: Response;
  try {
    upstream = await fetch(new URL(path, base), {
      method: "GET",
      headers: {
        accept: "application/json",
        authorization: "Bearer " + apiToken,
      },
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
      "Vary": "Authorization",
    },
  });
}
