import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { OwnerShell } from "../../components/shell";
import { getSessionApi } from "../../lib/api/server";

/**
 * Shown in the shell when a usable session exists but the C-001 user projection cannot be read.
 * The marker keeps the chrome truthful during a gateway outage instead of inventing a name.
 */
const UNAVAILABLE_DISPLAY_NAME = "—";

/**
 * Chrome for the authenticated owner routes (Global Flow: Authentication gate, NFR-019).
 *
 * Middleware is the signed-out gate: it sends a deep link to Welcome with the sanitised `next`
 * target before this layout runs. This check is the server-side defence in depth for any request
 * that reaches the group without a usable session. The display name and locale are projected from
 * `GET /v1/users/me` through C-001; the bearer token stays in the server-only session cookie.
 */
export default async function OwnerLayout({ children }: { children: ReactNode }) {
  const api = await getSessionApi();
  if (api === null) {
    redirect("/welcome");
  }

  // A rejected projection does not redirect: the signed-in route cannot see its own URL, and a
  // redirect to Welcome would bounce back here through the middleware, looping while a revoked
  // access token still looks current. The child screen owns re-authentication (NFR-019).
  const currentUser = await api.client.call("getCurrentUser");

  return (
    <OwnerShell
      displayName={currentUser.ok ? currentUser.data.displayName : UNAVAILABLE_DISPLAY_NAME}
      locale={currentUser.ok ? currentUser.data.locale : undefined}
    >
      {children}
    </OwnerShell>
  );
}
