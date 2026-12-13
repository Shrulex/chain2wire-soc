import { timingSafeEqual } from "node:crypto";

const MIN_SECRET_BYTES = 32;
const MAX_SECRET_BYTES = 512;

export function isLiveUiSecretConfigured(value: string | undefined): value is string {
  if (typeof value !== "string" || value.trim() !== value || value.length === 0) return false;
  const size = Buffer.byteLength(value, "utf8");
  return size >= MIN_SECRET_BYTES && size <= MAX_SECRET_BYTES;
}

export function matchesLiveUiBearer(
  authorization: string | null | undefined,
  expected: string | undefined,
): boolean {
  if (!isLiveUiSecretConfigured(expected) || typeof authorization !== "string") return false;
  const match = /^Bearer ([^\s]+)$/i.exec(authorization);
  if (!match) return false;
  const supplied = Buffer.from(match[1], "utf8");
  const configured = Buffer.from(expected, "utf8");
  if (supplied.length !== configured.length) return false;
  return timingSafeEqual(supplied, configured);
}

export function isAllowedLiveApiBase(value: string | undefined): boolean {
  if (typeof value !== "string" || value.length === 0 || value.trim() !== value) return false;
  try {
    const base = new URL(value);
    if (!["http:", "https:"].includes(base.protocol)) return false;
    if (base.username || base.password || base.search || base.hash || base.pathname !== "/") return false;

    const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
    // "live-api" is the fixed service name on the private Compose network.
    // It is intentionally the only non-loopback host allowed to use HTTP.
    const privateComposeHosts = new Set(["live-api"]);
    if (
      base.protocol !== "https:"
      && !localHosts.has(base.hostname.toLowerCase())
      && !privateComposeHosts.has(base.hostname.toLowerCase())
    ) return false;

    return true;
  } catch {
    return false;
  }
}
