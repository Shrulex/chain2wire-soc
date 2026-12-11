import { proxySoc } from "@/lib/proxy";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const query = new URLSearchParams();
  for (const key of ["q", "cve_id", "ransomware_campaign", "limit"]) {
    const value = url.searchParams.get(key);
    if (value) query.set(key, value);
  }
  if (!query.has("limit")) query.set("limit", "50");
  return proxySoc("/api/v1/threat-intel/kev?" + query.toString());
}
