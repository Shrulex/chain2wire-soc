import { proxyLiveRead } from "@/lib/live-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function PATCH(
  request: Request,
  context: { params: Promise<{ incidentId: string }> },
) {
  const { incidentId } = await context.params;
  if (!/^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}$/.test(incidentId)) {
    return Response.json(
      { detail: "Invalid LIVE incident identifier." },
      { status: 422, headers: { "Cache-Control": "private, no-store, max-age=0" } },
    );
  }
  return proxyLiveRead(
    request,
    `/v1/incidents/${encodeURIComponent(incidentId)}/case`,
    "PATCH",
  );
}
