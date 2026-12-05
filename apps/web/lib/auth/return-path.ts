/**
 * Return-path handling for the authentication gate (Global Flow: Authentication gate).
 *
 * A deep link while signed out goes to Welcome and comes back to the requested route after sign-in.
 * Only a same-origin absolute path is accepted, so the `next` parameter cannot become an open
 * redirect or a protocol-relative hop.
 */

export const DEFAULT_AUTHENTICATED_PATH = "/home";

/** Routes that open the signed-out flow. A signed-in owner does not stay on them. */
export const SIGNED_OUT_ROUTES = ["/welcome", "/age", "/sign-up"] as const;

export function isSignedOutRoute(pathname: string): boolean {
  return SIGNED_OUT_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`),
  );
}

/**
 * Returns the path and query of a safe internal target, or null when the value is missing,
 * external, protocol-relative, or contains a control character. The hash is dropped: it never
 * reaches the server and must not round-trip through a redirect.
 */
export function sanitizeReturnPath(value: string | null | undefined): string | null {
  if (value === null || value === undefined) return null;
  const candidate = value.trim();
  if (candidate.length === 0) return null;
  if (!candidate.startsWith("/") || candidate.startsWith("//")) return null;
  if (candidate.includes("\\")) return null;
  if (/[\u0000-\u001F\u007F]/u.test(candidate)) return null;

  const base = "https://umbra.invalid";
  let url: URL;
  try {
    url = new URL(candidate, base);
  } catch {
    return null;
  }
  if (url.origin !== base) return null;
  return `${url.pathname}${url.search}`;
}

/** The current path and query, encoded for the `next` parameter of the sign-in entry point. */
export function returnPathFor(pathname: string, search: string): string {
  const searchSuffix = search.length > 0 && search !== "?" ? search : "";
  return `/welcome?next=${encodeURIComponent(`${pathname}${searchSuffix}`)}`;
}
