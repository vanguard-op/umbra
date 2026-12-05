/**
 * Return-path handling for the staff authentication gate (Global Flow:
 * Authentication gate). Only a same-origin absolute path is accepted, so the
 * `next` parameter cannot become an open redirect.
 */

export const DEFAULT_ADMIN_PATH = "/admin";
export const ADMIN_SIGN_IN_PATH = "/admin/sign-in";

export function isAdminSignInPath(pathname: string): boolean {
  return pathname === ADMIN_SIGN_IN_PATH || pathname.startsWith(`${ADMIN_SIGN_IN_PATH}/`);
}

/**
 * Returns the path and query of a safe internal target, or null when the value
 * is missing, external, protocol-relative, or contains a control character.
 */
export function sanitizeAdminReturnPath(
  value: string | null | undefined,
): string | null {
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
  if (isAdminSignInPath(url.pathname)) return null;
  return `${url.pathname}${url.search}`;
}

/** The sign-in entry point for a deep link, preserving the requested route. */
export function adminSignInPathFor(
  pathname: string,
  search: string,
  expired = false,
): string {
  const suffix = search.length > 0 && search !== "?" ? search : "";
  const target = sanitizeAdminReturnPath(`${pathname}${suffix}`) ?? DEFAULT_ADMIN_PATH;
  const params = new URLSearchParams({ next: target });
  if (expired) params.set("expired", "1");
  return `${ADMIN_SIGN_IN_PATH}?${params.toString()}`;
}
