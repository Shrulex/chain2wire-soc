import { NextResponse } from "next/server";
import { proxyIngestion } from "@/lib/proxy-ingestion";

export async function POST(
  request: Request,
  context: { params: Promise<{ ruleId: string }> }
) {
  const { ruleId } = await context.params;
  if (!/^(local-[a-f0-9]{32}|[0-9a-f-]{36})$/i.test(ruleId)) {
    return NextResponse.json({ detail: "Rule identifier is invalid." }, { status: 400 });
  }

  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ detail: "Request body must be JSON." }, { status: 400 });
  }
  if (
    !payload ||
    typeof payload !== "object" ||
    !("enabled" in payload) ||
    typeof (payload as { enabled?: unknown }).enabled !== "boolean"
  ) {
    return NextResponse.json({ detail: "Request must contain an enabled boolean." }, { status: 422 });
  }

  return proxyIngestion(
    "/api/v1/rules/" + encodeURIComponent(ruleId) + "/enabled",
    {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ enabled: (payload as { enabled: boolean }).enabled })
    }
  );
}
