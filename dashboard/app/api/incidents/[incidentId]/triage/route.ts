import { proxySoc } from "@/lib/proxy";

export async function POST(
  _request: Request,
  context: { params: Promise<{ incidentId: string }> }
) {
  const { incidentId } = await context.params;
  return proxySoc(
    `/api/v1/incidents/${encodeURIComponent(incidentId)}/triage`,
    { method: "POST" }
  );
}
