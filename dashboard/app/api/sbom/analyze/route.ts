import { NextResponse } from "next/server";
import { isSameOriginMutation } from "@/lib/request-origin";
import { proxySoc } from "@/lib/proxy";

export const runtime = "nodejs";

const MAX_SBOM_BYTES = 2 * 1024 * 1024;
const FORMATS = new Set(["auto", "cyclonedx", "spdx"]);

export async function POST(request: Request) {
  if (!isSameOriginMutation(request)) {
    return NextResponse.json(
      { detail: "Cross-origin request is not allowed." },
      { status: 403 }
    );
  }
  const format = (request.headers.get("x-sbom-format") || "auto").toLowerCase();
  if (!FORMATS.has(format)) {
    return NextResponse.json({ detail: "Choose auto, CycloneDX or SPDX JSON." }, { status: 422 });
  }

  const allowExternal = request.headers.get("x-allow-external-osv") || "false";
  if (allowExternal !== "true" && allowExternal !== "false") {
    return NextResponse.json({ detail: "External OSV lookup consent must be true or false." }, { status: 400 });
  }

  const declaredLength = Number(request.headers.get("content-length") || 0);
  if (Number.isFinite(declaredLength) && declaredLength > MAX_SBOM_BYTES) {
    return NextResponse.json({ detail: "SBOM file exceeds the 2 MiB limit." }, { status: 413 });
  }
  if (!request.body) {
    return NextResponse.json({ detail: "Select a CycloneDX or SPDX JSON file." }, { status: 400 });
  }

  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const item = await reader.read();
      if (item.done) break;
      total += item.value.byteLength;
      if (total > MAX_SBOM_BYTES) {
        await reader.cancel();
        return NextResponse.json({ detail: "SBOM file exceeds the 2 MiB limit." }, { status: 413 });
      }
      chunks.push(item.value);
    }
  } catch {
    return NextResponse.json({ detail: "SBOM upload stream ended unexpectedly. Try again." }, { status: 400 });
  } finally {
    reader.releaseLock();
  }
  if (total === 0) {
    return NextResponse.json({ detail: "The selected SBOM file is empty." }, { status: 400 });
  }

  const body = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }

  return proxySoc("/api/v1/sbom/analyze", {
    method: "POST",
    headers: {
      "content-type": "application/octet-stream",
      "x-sbom-format": format,
      "x-allow-external-osv": allowExternal
    },
    body
  });
}
