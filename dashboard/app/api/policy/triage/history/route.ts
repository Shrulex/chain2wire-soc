import { proxySoc } from "@/lib/proxy";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const requested = Number(url.searchParams.get("limit") || "50");
  const limit = Number.isInteger(requested)
    ? Math.min(100, Math.max(1, requested))
    : 50;
  return proxySoc("/api/v1/policy/triage/history?limit=" + String(limit));
}
