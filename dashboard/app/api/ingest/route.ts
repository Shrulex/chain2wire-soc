import { NextResponse } from "next/server";
import { isSameOriginMutation } from "@/lib/request-origin";
import { MAX_UPLOAD_BYTES, proxyIngestion } from "@/lib/proxy-ingestion";

export const runtime = "nodejs";

const FORMATS = new Set([
  "auto", "json", "jsonl", "ocsf-json", "gelf-json", "csv", "tsv",
  "zeek-jsonl", "zeek-tsv", "cef", "syslog-rfc5424", "xml", "pcap"
]);

export async function POST(request: Request) {
  if (!isSameOriginMutation(request)) {
    return NextResponse.json(
      { detail: "Cross-origin mutation request is not allowed." },
      { status: 403 }
    );
  }

  const declaredLength = Number(request.headers.get("content-length") || 0);
  if (Number.isFinite(declaredLength) && declaredLength > MAX_UPLOAD_BYTES) {
    return NextResponse.json({ detail: "The file exceeds the 10 MiB upload limit." }, { status: 413 });
  }
  if (!request.body) {
    return NextResponse.json({ detail: "Upload body is empty. Choose a telemetry file and try again." }, { status: 400 });
  }

  const format = request.headers.get("x-source-format") || "auto";
  if (!FORMATS.has(format)) {
    return NextResponse.json({ detail: "Choose one of the supported input formats." }, { status: 422 });
  }
  const sourceName = (request.headers.get("x-source-name") || "uploaded-telemetry")
    .replace(/[\r\n\t]/g, "_").trim().slice(0, 256);
  if (!sourceName) {
    return NextResponse.json({ detail: "Source label must contain at least one character." }, { status: 400 });
  }

  const scenarioId = request.headers.get("x-scenario-id")?.trim() || "";
  if (scenarioId.length > 128) {
    return NextResponse.json({ detail: "Investigation scope ID must not exceed 128 characters." }, { status: 422 });
  }
  if (/[\x00-\x1f\x7f]/.test(scenarioId)) {
    return NextResponse.json({ detail: "Investigation scope ID must not contain control characters." }, { status: 422 });
  }

  const mappingHeader = request.headers.get("x-field-mapping") || "";
  if (mappingHeader.length > 8192) {
    return NextResponse.json({ detail: "Field mapping exceeds the 8 KiB limit." }, { status: 413 });
  }
  let mapping: Record<string, string> = {};
  if (mappingHeader) {
    try {
      const parsed: unknown = JSON.parse(mappingHeader);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("mapping must be a JSON object");
      }
      if (Object.entries(parsed).some((entry) => typeof entry[1] !== "string")) {
        throw new Error("all mapping values must be strings");
      }
      mapping = parsed as Record<string, string>;
    } catch (cause) {
      return NextResponse.json(
        { detail: cause instanceof Error ? "Invalid field mapping: " + cause.message : "Invalid field mapping JSON." },
        { status: 422 }
      );
    }
  }

  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const part = await reader.read();
      if (part.done) break;
      total += part.value.byteLength;
      if (total > MAX_UPLOAD_BYTES) {
        await reader.cancel();
        return NextResponse.json({ detail: "The file exceeds the 10 MiB upload limit." }, { status: 413 });
      }
      chunks.push(part.value);
    }
  } catch {
    return NextResponse.json({ detail: "The upload stream ended unexpectedly. Try the file again." }, { status: 400 });
  } finally {
    reader.releaseLock();
  }

  if (total === 0) {
    return NextResponse.json({ detail: "The selected file is empty." }, { status: 400 });
  }
  const body = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }

  const headers = new Headers({
    "content-type": "application/octet-stream",
    "x-source-format": format,
    "x-source-name": sourceName
  });
  if (scenarioId) headers.set("x-scenario-id", scenarioId);
  if (Object.keys(mapping).length) headers.set("x-field-mapping", JSON.stringify(mapping));

  return proxyIngestion("/api/v1/ingest", {
    method: "POST",
    headers,
    body
  });
}
