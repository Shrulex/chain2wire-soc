export function shortId(value: string, size = 10): string {
  if (value.length <= size) return value;
  return `${value.slice(0, size)}…`;
}

export function dateTime(value?: string | null): string {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return "Unknown time";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short"
  }).format(parsed);
}

export function percentage(value?: number | null): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  return `${(value * 100).toFixed(1)}%`;
}

export function verdictClass(verdict?: string | null): string {
  switch (verdict) {
    case "ESCALATE_BLOCK":
    case "PASS_EXPLOIT":
      return "status-danger";
    case "DISMISS_FP":
    case "NO_EXPLOIT":
      return "status-safe";
    case "NEEDS_HUMAN":
    case "TIMEOUT":
    case "HARNESS_ERROR":
    case "INCONCLUSIVE":
      return "status-review";
    default:
      return "status-neutral";
  }
}

export function textValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
