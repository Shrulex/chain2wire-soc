import { proxyLiveContext } from "@/lib/live-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  return proxyLiveContext(request);
}
