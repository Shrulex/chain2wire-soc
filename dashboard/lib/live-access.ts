import { NextResponse } from "next/server";
import { isAllowedLiveApiBase } from "@/lib/live-auth";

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
  const configured = process.env.LIVE_SOC_API_BASE_URL;
  if (!configured || !isAllowedLiveApiBase(configured)) return null;
  return new URL(configured);
}

async function readBoundedBody(request: Request, maximumBytes: number): Promise<Uint8Array> {
  const declaredLength = request.headers.get("content-length");
  if (declaredLength !== null) {
    const parsedLength = Number(declaredLength);
    if (!Number.isSafeInteger(parsedLength) || parsedLength < 0 || parsedLength > maximumBytes) {
      throw new RangeError("request body exceeds the configured limit");
    }
  }
  const reader = request.body?.getReader();
  if (!reader) return new Uint8Array();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const item = await reader.read();
      if (item.done) break;
      total += item.value.byteLength;
      if (total > maximumBytes) {
        await reader.cancel();
        throw new RangeError("request body exceeds the configured limit");
      }
      chunks.push(item.value);
    }
  } finally {
    reader.releaseLock();
  }
  const result = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    result.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return result;
}

export async function proxyLiveRead(
  request: Request,
  path: string,
  method: "GET" | "PATCH" = "GET",
): Promise<NextResponse> {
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


export async function proxyLiveContext(request: Request): Promise<NextResponse> {
  const authorization = request.headers.get("authorization") || "";
  if (!/^Bearer [A-Za-z0-9._~-]{40,16384}$/.test(authorization)) {
    return privateJson("A valid operator JWT is required.", 401);
  }
  const base = configuredBase();
  if (!base) return privateJson("LIVE backend URL is not configured or is not HTTPS.", 503);

  let parsed: unknown;
  try {
    const bytes = await readBoundedBody(request, 1024 * 1024);
    if (bytes.byteLength === 0) return privateJson("Context request body is empty.", 400);
    parsed = JSON.parse(new TextDecoder().decode(bytes));
  } catch (error) {
    if (error instanceof RangeError) return privateJson("Context request exceeds the 1 MiB limit.", 413);
    return privateJson("Context request must be valid JSON.", 400);
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return privateJson("Context request must be a JSON object.", 422);
  }
  const value = parsed as Record<string, unknown>;
  if (!["pull_request", "build_scenario", "zeek_connection"].includes(String(value.record_type))) {
    return privateJson("Only pull_request, build_scenario and zeek_connection context records are accepted.", 422);
  }
  if (!value.payload || typeof value.payload !== "object" || Array.isArray(value.payload)) {
    return privateJson("Context payload must be a JSON object.", 422);
  }
  const payload = value.payload as Record<string, unknown>;
  if (
    typeof payload.event_id !== "string" ||
    !payload.event_id.trim() ||
    payload.event_id.length > 512 ||
    /[\\u0000-\\u001f\\u007f]/.test(payload.event_id)
  ) {
    return privateJson("Context payload requires a bounded, control-free event_id.", 422);
  }
  if (
    typeof payload.scenario_id !== "string" ||
    !payload.scenario_id.trim() ||
    payload.scenario_id.length > 128 ||
    /[\\u0000-\\u001f\\u007f]/.test(payload.scenario_id)
  ) {
    return privateJson("Context payload requires a bounded, control-free scenario_id.", 422);
  }

  let upstream: Response;
  try {
    upstream = await fetch(new URL("/v1/context", base), {
      method: "POST",
      headers: {
        accept: "application/json",
        authorization,
        "content-type": "application/json",
      },
      body: JSON.stringify(value),
      cache: "no-store",
      signal: AbortSignal.timeout(15_000),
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

export async function proxyLiveTelemetry(request: Request): Promise<NextResponse> {
  const authorization = request.headers.get("authorization") || "";
  if (!/^Bearer [A-Za-z0-9._~-]{40,16384}$/.test(authorization)) {
    return privateJson("A valid operator JWT is required.", 401);
  }
  const base = configuredBase();
  if (!base) return privateJson("LIVE backend URL is not configured or is not HTTPS.", 503);

  const format = request.headers.get("x-source-format") || "auto";
  if (!["auto", "zeek-jsonl", "zeek-tsv"].includes(format)) {
    return privateJson("LIVE file import currently accepts auto-detected or explicit Zeek JSONL/TSV only.", 422);
  }
  const sourceName = (request.headers.get("x-source-name") || "zeek-conn.log")
    .replaceAll(String.fromCharCode(13), "_")
    .replaceAll(String.fromCharCode(10), "_")
    .replaceAll(String.fromCharCode(9), "_")
    .trim().slice(0, 256);
  if (!sourceName) return privateJson("Source label must contain at least one character.", 422);
  const scenarioId = (request.headers.get("x-scenario-id") || "").trim();
  const hasControl = Array.from(scenarioId).some((character) => {
    const code = character.charCodeAt(0);
    return code < 32 || code === 127;
  });
  if (scenarioId.length > 128 || hasControl) {
    return privateJson("Investigation scope ID must be at most 128 characters without control characters.", 422);
  }

  let bytes: Uint8Array;
  try {
    bytes = await readBoundedBody(request, 10 * 1024 * 1024);
    if (bytes.byteLength === 0) return privateJson("Choose a Zeek file to import.", 400);
  } catch (error) {
    if (error instanceof RangeError) return privateJson("The file exceeds the 10 MiB upload limit.", 413);
    return privateJson("The upload body could not be read.", 400);
  }

  const headers: Record<string, string> = {
    accept: "application/json",
    authorization,
    "content-type": "application/octet-stream",
    "x-source-format": format,
    "x-source-name": sourceName,
  };
  if (scenarioId) headers["x-scenario-id"] = scenarioId;
  const uploadBody = new ArrayBuffer(bytes.byteLength);
  new Uint8Array(uploadBody).set(bytes);

  let upstream: Response;
  try {
    upstream = await fetch(new URL("/v1/telemetry", base), {
      method: "POST",
      headers,
      body: uploadBody,
      cache: "no-store",
      signal: AbortSignal.timeout(30_000),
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
