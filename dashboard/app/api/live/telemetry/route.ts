import { proxyLiveTelemetry } from "@/lib/live-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  return proxyLiveTelemetry(request);
}
