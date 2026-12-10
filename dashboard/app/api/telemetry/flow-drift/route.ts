import { proxySoc } from "@/lib/proxy";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const limit = url.searchParams.get("limit") || "100";
  return proxySoc("/api/v1/telemetry/flow-drift?limit=" + encodeURIComponent(limit));
}
