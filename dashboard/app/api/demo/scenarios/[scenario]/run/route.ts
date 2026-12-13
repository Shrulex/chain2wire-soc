import { proxyDemo } from "@/lib/demo-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(
  request: Request,
  context: { params: Promise<{ scenario: string }> },
) {
  const { scenario } = await context.params;
  if (!/^[a-z0-9-]{3,80}$/.test(scenario)) {
    return Response.json(
      { detail: "Invalid DEMO scenario identifier." },
      { status: 422, headers: { "Cache-Control": "private, no-store, max-age=0" } },
    );
  }
  return proxyDemo(
    request,
    `/api/v1/demo/scenarios/${encodeURIComponent(scenario)}/run`,
    "POST",
    "DEMO_OPERATOR_TOKEN",
  );
}
