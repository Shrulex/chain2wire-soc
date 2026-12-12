import { randomUUID } from "node:crypto";
import { NextResponse } from "next/server";

export async function POST() {
  const requestId = randomUUID().replace(/-/g, "");
  return NextResponse.json(
    { detail: "The hosted research demo is read-only; triage mutations are disabled." },
    {
      status: 405,
      headers: {
        Allow: "GET",
        "X-Request-ID": requestId
      }
    }
  );
}
