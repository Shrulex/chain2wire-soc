import { timingSafeEqual } from "node:crypto";

const MIN_SECRET_BYTES = 32;
const MAX_SECRET_BYTES = 512;

export function isCandidateAccessSecretConfigured(value: string | undefined): value is string {
  if (typeof value !== "string" || value.trim() !== value || value.length === 0) return false;
  const size = Buffer.byteLength(value, "utf8");
  return size >= MIN_SECRET_BYTES && size <= MAX_SECRET_BYTES;
}

export function matchesCandidateAccessBearer(
  authorization: string | null | undefined,
  expected: string | undefined,
): boolean {
  if (!isCandidateAccessSecretConfigured(expected) || typeof authorization !== "string") {
    return false;
  }
  const match = /^Bearer ([^\s]+)$/i.exec(authorization);
  if (!match) return false;
  const supplied = Buffer.from(match[1], "utf8");
  const configured = Buffer.from(expected, "utf8");
  if (supplied.length !== configured.length) return false;
  return timingSafeEqual(supplied, configured);
}
