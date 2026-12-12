import { proxySoc } from "@/lib/proxy";

export async function GET(request: Request) {
  const incoming = new URL(request.url);
  const raw = Number.parseInt(incoming.searchParams.get("limit") || "100", 10);
  const limit = Number.isFinite(raw) ? Math.max(1, Math.min(raw, 500)) : 100;
  return proxySoc("/api/v1/telemetry/sigma-matches?limit=" + String(limit));
}
