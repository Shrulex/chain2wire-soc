import type { EvidenceRecord, Incident, IncidentDetail } from "@/lib/types";

export type EvidenceSnapshot = {
  incidents: Incident[];
  details: IncidentDetail[];
  records: EvidenceRecord[];
};

async function readPayload(response: Response, context: string): Promise<unknown> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload && typeof payload === "object" && "detail" in payload
      && typeof payload.detail === "string"
      ? payload.detail
      : context + " request failed with HTTP " + response.status;
    throw new Error(detail);
  }
  return payload;
}

export async function loadEvidenceSnapshot(): Promise<EvidenceSnapshot> {
  const listResponse = await fetch("/api/incidents?limit=200", { cache: "no-store" });
  const listPayload = await readPayload(listResponse, "Incident list");
  if (!Array.isArray(listPayload)) {
    throw new Error("SOC API returned an invalid incident list.");
  }

  const incidents = listPayload as Incident[];
  const details = await Promise.all(incidents.map(async (incident) => {
    const response = await fetch(
      "/api/incidents/" + encodeURIComponent(incident.incident_id),
      { cache: "no-store" }
    );
    const payload = await readPayload(response, "Incident detail");
    if (!payload || typeof payload !== "object" || !("incident" in payload) || !("records" in payload)) {
      throw new Error("SOC API returned an invalid incident detail.");
    }
    return payload as IncidentDetail;
  }));

  return {
    incidents,
    details,
    records: details.flatMap((detail) => detail.records)
  };
}

export async function loadFlowDriftObservations(limit = 200): Promise<EvidenceRecord[]> {
  const response = await fetch(
    "/api/telemetry/flow-drift?limit=" + encodeURIComponent(String(limit)),
    { cache: "no-store" }
  );
  const payload = await readPayload(response, "Flow drift telemetry");
  if (!Array.isArray(payload)) {
    throw new Error("SOC API returned an invalid flow-drift telemetry list.");
  }
  return payload as EvidenceRecord[];
}

export function detailText(record: EvidenceRecord, key: string): string {
  const value = record.details[key];
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (Array.isArray(value)) return value.map((item) => String(item)).join(", ") || "—";
  return JSON.stringify(value);
}

export function numberValue(record: EvidenceRecord, key: string): number | null {
  const value = record.details[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export function arrayValue(record: EvidenceRecord, key: string): string[] {
  const value = record.details[key];
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}
