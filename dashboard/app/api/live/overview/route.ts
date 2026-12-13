import { proxyLiveRead } from "@/lib/live-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  return proxyLiveRead(request, "/v1/overview");
}
