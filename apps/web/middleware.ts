/**
 * Signed-out gate and return-path redirect (Global Flow: Authentication gate, NFR-019).
 *
 * Middleware is a coarse gate, not the authorization check: the server still validates the session
 * on every request. It redirects a signed-out deep link to Welcome with the requested route, and it
 * rotates an expired access token once so the owner stays on the screen they asked for.
 */
import { NextResponse, type NextRequest } from "next/server";

import { refreshSessionTokens } from "./lib/auth/refresh";
import {
  isPendingAccountRoute,
  isSignedOutRoute,
  returnPathFor,
  sanitizeReturnPath,
  DEFAULT_AUTHENTICATED_PATH,
} from "./lib/auth/return-path";
import {
  SESSION_COOKIE,
  decodeSessionCookie,
  encodeSessionCookie,
  hasUsableSession,
  isAccessTokenExpired,
  sessionCookieOptions,
} from "./lib/auth/session-cookie";

/** Routes that complete without a session: onboarding entry, the invite consent route, and APIs. */
const PUBLIC_PREFIXES = ["/api", "/_next", "/invite", "/consent"] as const;

function isPublicPath(pathname: string): boolean {
  if (pathname === "/") return true;
  if (isSignedOutRoute(pathname)) return true;
  return PUBLIC_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}

function redirectTo(request: NextRequest, destination: string): NextResponse {
  return NextResponse.redirect(new URL(destination, request.url));
}

function clearCookie(response: NextResponse): NextResponse {
  response.cookies.delete(SESSION_COOKIE);
  return response;
}

export async function middleware(request: NextRequest): Promise<NextResponse> {
  const { pathname, search } = request.nextUrl;
  const cookie = request.cookies.get(SESSION_COOKIE)?.value;
  const session = decodeSessionCookie(cookie);
  const usable = session !== null && hasUsableSession(session);

  if (!usable) {
    if (isPublicPath(pathname)) {
      // A stale cookie on a signed-out route is cleared so the browser does not keep sending it.
      const response = NextResponse.next();
      return cookie === undefined ? response : clearCookie(response);
    }
    const response = redirectTo(request, returnPathFor(pathname, search));
    return cookie === undefined ? response : clearCookie(response);
  }

  if (isSignedOutRoute(pathname) && !isPendingAccountRoute(pathname)) {
    const next = sanitizeReturnPath(request.nextUrl.searchParams.get("next"));
    return redirectTo(request, next ?? DEFAULT_AUTHENTICATED_PATH);
  }

  // Age Attestation is the signed-out flow's one pending-account entry point: the page reads the
  // account status and redirects a settled account itself, because the coarse cookie gate cannot
  // tell a pending account from an active one without the gateway's User projection.

  // An access token that has expired is rotated once for a page navigation; the rotated refresh
  // credential is single-use, so the new cookie must be written in the same response and a redirect
  // replays the request with it. A server action must not be redirected — that would drop its body —
  // so the action rotates the session itself through `lib/auth/refresh.ts` and replays its write.
  if ((request.method === "GET" || request.method === "HEAD") && isAccessTokenExpired(session)) {
    const outcome = await refreshSessionTokens(session);
    if (outcome.status === "refreshed") {
      const response = redirectTo(request, `${pathname}${search}`);
      response.cookies.set(
        SESSION_COOKIE,
        encodeSessionCookie(outcome.session),
        sessionCookieOptions(outcome.session),
      );
      return response;
    }
    if (outcome.status === "rejected") {
      return clearCookie(redirectTo(request, returnPathFor(pathname, search)));
    }
    // Gateway unreachable: let the request through, where the screen shows its offline state.
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico|css|js|map|txt|woff|woff2)$).*)",
  ],
};
