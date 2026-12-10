import { NextResponse } from "next/server";

export async function GET() {
  return NextResponse.json({
    status: "ok",
    service: "chain2wire-soc-dashboard",
    mode: "read-only-research-demo"
  });
}
