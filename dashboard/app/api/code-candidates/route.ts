import { NextResponse } from "next/server";
import { proxySoc } from "@/lib/proxy";
import {
  isCandidateAccessSecretConfigured,
  matchesCandidateAccessBearer
} from "@/lib/candidate-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function privateJson(body: Record<string, unknown>, status: number) {
  return NextResponse.json(body, {
    status,
    headers: {
      "Cache-Control": "private, no-store, max-age=0",
      "Vary": "Authorization"
    }
  });
}

export async function GET(request: Request) {
  const uiToken = process.env.SOC_CANDIDATES_UI_TOKEN;
  const socReadToken = process.env.SOC_API_READ_TOKEN;

  // Both credentials are independent and must be present. The dashboard UI
  // token is never forwarded upstream; the SOC read token never reaches the browser.
  if (
    !isCandidateAccessSecretConfigured(uiToken)
    || !isCandidateAccessSecretConfigured(socReadToken)
  ) {
    return privateJson(
      { detail: "Private code-candidate inventory is disabled in this dashboard environment." },
      503
    );
  }

  if (!matchesCandidateAccessBearer(request.headers.get("authorization"), uiToken)) {
    return privateJson({ detail: "Valid local dashboard operator token required." }, 401);
  }

  const incoming = new URL(request.url);
  const rawLimit = incoming.searchParams.get("limit") ?? "100";
  if (!/^\d+$/.test(rawLimit)) {
    return privateJson({ detail: "limit must be an integer between 1 and 200." }, 422);
  }
  const limit = Number(rawLimit);
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 200) {
    return privateJson({ detail: "limit must be an integer between 1 and 200." }, 422);
  }

  const response = await proxySoc(`/api/v1/code-candidates?limit=${limit}`);
  response.headers.set("Cache-Control", "private, no-store, max-age=0");
  response.headers.set("Vary", "Authorization");
  return response;
}
