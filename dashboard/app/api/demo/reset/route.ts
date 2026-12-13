import { proxyDemo } from "@/lib/demo-access";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  return proxyDemo(request, "/api/v1/demo/reset", "POST", "DEMO_RESET_TOKEN");
}
