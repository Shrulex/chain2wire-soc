import { NextResponse } from "next/server";
import { proxyLiveRead } from "@/lib/live-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const rawLimit = url.searchParams.get("limit") ?? "100";
  if (!/^\d+$/.test(rawLimit)) {
    return NextResponse.json(
      { detail: "limit must be an integer between 1 and 200." },
      { status: 422, headers: { "Cache-Control": "private, no-store, max-age=0" } },
    );
  }
  const limit = Number(rawLimit);
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 200) {
    return NextResponse.json(
      { detail: "limit must be an integer between 1 and 200." },
      { status: 422, headers: { "Cache-Control": "private, no-store, max-age=0" } },
    );
  }
  return proxyLiveRead(request, `/v1/incidents?limit=${limit}`);
}
