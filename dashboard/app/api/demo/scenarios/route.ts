import { proxyDemo } from "@/lib/demo-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  return proxyDemo(request, "/api/v1/demo/scenarios", "GET", "DEMO_READ_TOKEN");
}
