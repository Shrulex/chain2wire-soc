import { proxyIngestion } from "@/lib/proxy-ingestion";

export async function GET() {
  return proxyIngestion("/api/v1/ingest/formats");
}
