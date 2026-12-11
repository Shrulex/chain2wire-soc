import { NextResponse } from "next/server";
import { proxyIngestion } from "@/lib/proxy-ingestion";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const raw = Number.parseInt(url.searchParams.get("limit") || "100", 10);
  const limit = Number.isFinite(raw) ? Math.max(1, Math.min(raw, 500)) : 100;
  return proxyIngestion("/api/v1/rules/matches?limit=" + String(limit));
}

