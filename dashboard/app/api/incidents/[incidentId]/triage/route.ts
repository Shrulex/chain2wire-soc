import { NextResponse } from "next/server";

export async function POST() {
  return NextResponse.json(
    { detail: "The hosted research demo is read-only; triage mutations are disabled." },
    { status: 405, headers: { Allow: "GET" } }
  );
}
