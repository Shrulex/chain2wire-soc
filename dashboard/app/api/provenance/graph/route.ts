import { proxySoc } from "@/lib/proxy";

export async function GET(request: Request) {
  const incoming = new URL(request.url);
  const query = new URLSearchParams();
  for (const key of ["limit", "scenario_id", "record_type"]) {
    const value = incoming.searchParams.get(key);
    if (value !== null && value.trim() !== "") query.set(key, value.trim());
  }
  if (!query.has("limit")) query.set("limit", "1000");
  return proxySoc("/api/v1/provenance/graph?" + query.toString());
}
