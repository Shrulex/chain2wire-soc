import { NextResponse } from "next/server";
import { MAX_UPLOAD_BYTES, proxyIngestion } from "@/lib/proxy-ingestion";

export const runtime = "nodejs";

export async function POST(request: Request) {
  const contentLength = Number(request.headers.get("content-length") || 0);
  if (Number.isFinite(contentLength) && contentLength > MAX_UPLOAD_BYTES + 64 * 1024) {
    return NextResponse.json({ detail: "The multipart upload exceeds the 10 MiB file limit." }, { status: 413 });
  }
  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return NextResponse.json(
      { detail: "The upload form could not be read. Select a supported telemetry file and try again." },
      { status: 400 }
    );
  }

  const file = form.get("file");
  if (!(file instanceof File)) {
    return NextResponse.json({ detail: "Choose a telemetry file before importing." }, { status: 400 });
  }
  if (file.size === 0) {
    return NextResponse.json({ detail: "The selected file is empty." }, { status: 400 });
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return NextResponse.json({ detail: "The selected file exceeds the 10 MiB upload limit." }, { status: 413 });
  }

  const formatValue = form.get("format");
  const fileFormat = typeof formatValue === "string" ? formatValue : "auto";
  const supported = new Set([
    "auto", "json", "jsonl", "ocsf-json", "csv", "tsv",
    "zeek-jsonl", "zeek-tsv", "cef", "syslog-rfc5424"
  ]);
  if (!supported.has(fileFormat)) {
    return NextResponse.json({ detail: "Choose one of the supported input formats." }, { status: 422 });
  }

  const sourceValue = form.get("sourceName");
  const sourceName = typeof sourceValue === "string" && sourceValue.trim()
    ? sourceValue.trim().replace(/[\\r\\n\\t]/g, "_").slice(0, 256)
    : file.name.replace(/[\\r\\n\\t]/g, "_").slice(0, 256);

  const mappingValue = form.get("fieldMapping");
  let fieldMapping: Record<string, string> = {};
  if (typeof mappingValue === "string" && mappingValue.trim()) {
    if (mappingValue.length > 8192) {
      return NextResponse.json({ detail: "Field mapping exceeds the 8 KiB limit." }, { status: 413 });
    }
    try {
      const parsed: unknown = JSON.parse(mappingValue);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        throw new Error("mapping must be a JSON object");
      }
      if (Object.entries(parsed).some((entry) => typeof entry[1] !== "string")) {
        throw new Error("all mapping values must be strings");
      }
      fieldMapping = parsed as Record<string, string>;
    } catch (cause) {
      return NextResponse.json(
        { detail: cause instanceof Error ? "Invalid field mapping: " + cause.message : "Invalid field mapping JSON." },
        { status: 422 }
      );
    }
  }

  const headers = new Headers({
    "content-type": "application/octet-stream",
    "x-source-format": fileFormat,
    "x-source-name": sourceName
  });
  if (Object.keys(fieldMapping).length) {
    headers.set("x-field-mapping", JSON.stringify(fieldMapping));
  }

  return proxyIngestion("/api/v1/ingest", {
    method: "POST",
    headers,
    body: new Uint8Array(await file.arrayBuffer())
  });
}
