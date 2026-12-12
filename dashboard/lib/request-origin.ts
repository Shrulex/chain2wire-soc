/**
 * Require browser mutation requests to originate from this dashboard origin.
 *
 * The dashboard proxies privileged server-side credentials; never infer
 * same-origin from a missing Origin header. Fetch Metadata is an additional
 * fail-closed signal for cross-site and sibling-origin browser requests.
 */
export function isSameOriginMutation(request: Request): boolean {
  const fetchSite = request.headers.get("sec-fetch-site")?.trim().toLowerCase();
  if (fetchSite && fetchSite !== "same-origin") {
    return false;
  }

  const origin = request.headers.get("origin");
  if (!origin) {
    return false;
  }

  try {
    return new URL(origin).origin === new URL(request.url).origin;
  } catch {
    return false;
  }
}
