import { proxySoc } from "@/lib/proxy";

const ALLOWED = [
  "q", "category", "outcome", "severity_min", "severity_max",
  "start_time", "end_time", "limit", "offset"
] as const;

export async function GET(request: Request) {
  const incoming = new URL(request.url);
  const query = new URLSearchParams();
  for (const key of ALLOWED) {
    const value = incoming.searchParams.get(key);
    if (value !== null && value.trim() !== "") query.set(key, value.trim());
  }
  if (!query.has("limit")) query.set("limit", "100");
  if (!query.has("offset")) query.set("offset", "0");
  return proxySoc("/api/v1/telemetry/search?" + query.toString());
}
