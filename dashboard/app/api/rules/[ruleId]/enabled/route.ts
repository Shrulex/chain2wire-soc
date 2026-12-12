import { NextResponse } from "next/server";
import { isSameOriginMutation } from "@/lib/request-origin";
import { proxyIngestion } from "@/lib/proxy-ingestion";

const MAX_TOGGLE_BODY_BYTES = 1024;

export async function POST(
  request: Request,
  context: { params: Promise<{ ruleId: string }> }
) {
  if (!isSameOriginMutation(request)) {
    return NextResponse.json(
      { detail: "Cross-origin mutation request is not allowed." },
      { status: 403 }
    );
  }

  const { ruleId } = await context.params;
  if (!/^(local-[a-f0-9]{32}|[0-9a-f-]{36})$/i.test(ruleId)) {
    return NextResponse.json({ detail: "Rule identifier is invalid." }, { status: 400 });
  }

  const declaredLength = request.headers.get("content-length");
  if (declaredLength !== null) {
    if (!/^\d+$/.test(declaredLength)) {
      return NextResponse.json({ detail: "Content-Length is invalid." }, { status: 400 });
    }
    if (Number(declaredLength) > MAX_TOGGLE_BODY_BYTES) {
      return NextResponse.json({ detail: "Rule toggle request exceeds the 1 KiB limit." }, { status: 413 });
    }
  }

  const reader = request.body?.getReader();
  if (!reader) {
    return NextResponse.json({ detail: "Request body must contain JSON." }, { status: 400 });
  }

  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_TOGGLE_BODY_BYTES) {
        await reader.cancel();
        return NextResponse.json({ detail: "Rule toggle request exceeds the 1 KiB limit." }, { status: 413 });
      }
      chunks.push(value);
    }
  } catch {
    return NextResponse.json({ detail: "Could not read the rule toggle request body." }, { status: 400 });
  } finally {
    reader.releaseLock();
  }

  if (total === 0) {
    return NextResponse.json({ detail: "Request body must contain JSON." }, { status: 400 });
  }

  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }

  let payload: unknown;
  try {
    const body = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    payload = JSON.parse(body);
  } catch {
    return NextResponse.json({ detail: "Request body must be valid UTF-8 JSON." }, { status: 400 });
  }
  if (
    !payload ||
    typeof payload !== "object" ||
    !("enabled" in payload) ||
    typeof (payload as { enabled?: unknown }).enabled !== "boolean"
  ) {
    return NextResponse.json({ detail: "Request must contain an enabled boolean." }, { status: 422 });
  }

  return proxyIngestion(
    "/api/v1/rules/" + encodeURIComponent(ruleId) + "/enabled",
    {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ enabled: (payload as { enabled: boolean }).enabled })
    }
  );
}
