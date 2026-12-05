import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { ConsoleShell } from "../../../components/console/console-shell";
import { readUsableAdminSession } from "../../../lib/server/session";

export const dynamic = "force-dynamic";

/**
 * Staff console shell (FEAT-014; NFR-013).
 *
 * Renders only for a usable session carrying a staff role. Middleware is the
 * coarse signed-out gate; this layout is the server-side defence in depth that
 * re-reads the cookie on every request. The capability set is resolved once and
 * passed to the screen, which asks `can(...)` rather than comparing roles.
 */
export default async function ConsoleLayout({ children }: { children: ReactNode }) {
  const session = await readUsableAdminSession();
  if (session === null) redirect("/admin/sign-in");

  // The cookie codec rejects a foreign role, so the identity handed to the shell
  // is always one the capability table can resolve.
  return <ConsoleShell staff={session.user}>{children}</ConsoleShell>;
}
