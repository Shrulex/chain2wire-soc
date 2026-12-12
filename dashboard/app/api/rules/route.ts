import { NextResponse } from "next/server";
import { isSameOriginMutation } from "@/lib/request-origin";
import { proxyIngestion } from "@/lib/proxy-ingestion";

const MAX_RULE_BYTES = 16 * 1024;

export async function GET() {
  return proxyIngestion("/api/v1/rules?limit=100");
}

export async function POST(request: Request) {
  if (!isSameOriginMutation(request)) {
    return NextResponse.json(
      { detail: "Cross-origin mutation request is not allowed." },
      { status: 403 }
    );
  }

  const reader = request.body?.getReader();
  if (!reader) {
    return NextResponse.json({ detail: "Rule upload body is empty." }, { status: 400 });
  }

  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_RULE_BYTES) {
        await reader.cancel();
        return NextResponse.json(
          { detail: "Sigma rule exceeds the 16 KiB upload limit." },
          { status: 413 }
        );
      }
      chunks.push(value);
    }
  } catch {
    return NextResponse.json({ detail: "Could not read the selected rule file." }, { status: 400 });
  }

  if (total === 0) {
    return NextResponse.json({ detail: "Rule upload is empty." }, { status: 400 });
  }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }

  let ruleText: string;
  try {
    ruleText = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return NextResponse.json({ detail: "Sigma rule must be UTF-8 YAML text." }, { status: 422 });
  }
  return proxyIngestion("/api/v1/rules/import", {
    method: "POST",
    headers: { "content-type": "application/yaml" },
    body: ruleText
  });
}
