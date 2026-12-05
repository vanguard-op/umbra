/**
 * Staff signed-out gate and return-path redirect (C-002; NFR-013, NFR-019).
 *
 * Middleware is a coarse gate, not the authorization check: the console layout
 * and every server action validate the session again, and the admin API
 * re-derives the role from the bearer token. It redirects a signed-out deep link
 * to staff sign-in with the requested route, and rotates an expired access token
 * once so the reviewer stays on the case they asked for.
 */
import { NextResponse, type NextRequest } from "next/server";

import { refreshAdminSessionTokens } from "./lib/server/refresh";
import {
  DEFAULT_ADMIN_PATH,
  adminSignInPathFor,
  isAdminSignInPath,
  sanitizeAdminReturnPath,
} from "./lib/server/return-path";
import {
  ADMIN_SESSION_COOKIE,
  decodeAdminSessionCookie,
  encodeAdminSessionCookie,
  hasUsableSession,
  isAccessTokenExpired,
  sessionCookieOptions,
} from "./lib/server/session-cookie";

function redirectTo(request: NextRequest, destination: string): NextResponse {
  return NextResponse.redirect(new URL(destination, request.url));
}

function clearCookie(response: NextResponse): NextResponse {
  response.cookies.delete(ADMIN_SESSION_COOKIE);
  return response;
}

export async function middleware(request: NextRequest): Promise<NextResponse> {
  const { pathname, search } = request.nextUrl;
  const cookie = request.cookies.get(ADMIN_SESSION_COOKIE)?.value;
  const session = decodeAdminSessionCookie(cookie);
  const usable = session !== null && hasUsableSession(session);

  if (!usable) {
    if (isAdminSignInPath(pathname)) {
      const response = NextResponse.next();
      return cookie === undefined ? response : clearCookie(response);
    }
    const response = redirectTo(request, adminSignInPathFor(pathname, search));
    return cookie === undefined ? response : clearCookie(response);
  }

  if (isAdminSignInPath(pathname)) {
    const next = sanitizeAdminReturnPath(request.nextUrl.searchParams.get("next"));
    return redirectTo(request, next ?? DEFAULT_ADMIN_PATH);
  }

  // A rotated refresh credential is single-use, so the new cookie is written in
  // the same response and a redirect replays the request with it. A server
  // action is never redirected here: it rotates through `lib/server/refresh.ts`
  // and replays its write.
  if ((request.method === "GET" || request.method === "HEAD") && isAccessTokenExpired(session)) {
    const outcome = await refreshAdminSessionTokens(session);
    if (outcome.status === "refreshed") {
      const response = redirectTo(request, `${pathname}${search}`);
      response.cookies.set(
        ADMIN_SESSION_COOKIE,
        encodeAdminSessionCookie(outcome.session),
        sessionCookieOptions(outcome.session),
      );
      return response;
    }
    if (outcome.status === "rejected") {
      return clearCookie(
        redirectTo(request, adminSignInPathFor(pathname, search, true)),
      );
    }
    // Gateway unreachable: let the request through, where the screen shows its
    // own error state rather than pretending the reviewer is signed out.
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/admin/:path*"],
};
