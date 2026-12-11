import { NextResponse } from "next/server";
import { proxySoc } from "@/lib/proxy";

export async function GET() {
  return proxySoc("/api/v1/policy/triage");
}

export async function PUT(request: Request) {
  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json(
      { detail: "Policy update must be a JSON object." },
      { status: 400 }
    );
  }

  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return NextResponse.json(
      { detail: "Policy update must be a JSON object." },
      { status: 400 }
    );
  }

  const value = payload as Record<string, unknown>;
  const allowed = new Set(["code_dismiss_score_max", "flow_dismiss_score_max"]);
  if (Object.keys(value).some((key) => !allowed.has(key)) ||
      Object.keys(value).length !== 2) {
    return NextResponse.json(
      { detail: "Only code_dismiss_score_max and flow_dismiss_score_max are configurable." },
      { status: 422 }
    );
  }

  for (const key of allowed) {
    const number = value[key];
    if (typeof number !== "number" || !Number.isFinite(number) || number < 0 || number > 1) {
      return NextResponse.json(
        { detail: key + " must be a finite number between 0 and 1." },
        { status: 422 }
      );
    }
  }

  return proxySoc("/api/v1/policy/triage", {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(value)
  });
}
