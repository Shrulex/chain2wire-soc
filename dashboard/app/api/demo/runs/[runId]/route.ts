import { proxyDemo } from "@/lib/demo-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(
  request: Request,
  context: { params: Promise<{ runId: string }> },
) {
  const { runId } = await context.params;
  if (!/^[a-f0-9-]{36}$/.test(runId)) {
    return Response.json(
      { detail: "Invalid DEMO run identifier." },
      { status: 422, headers: { "Cache-Control": "private, no-store, max-age=0" } },
    );
  }
  return proxyDemo(
    request,
    `/api/v1/demo/runs/${encodeURIComponent(runId)}`,
    "GET",
    "DEMO_READ_TOKEN",
  );
}
