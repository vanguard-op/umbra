import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { signOutStaffAction } from "../../actions/sign-in";
import { ConsoleShell } from "../../../components/console/console-shell";
import { adminSignInPathFor } from "../../../lib/server/return-path";
import { currentStaff } from "./_data/staff";

/**
 * The staff shell for Screens 20 and 21. A request without a usable session
 * never reaches a page or a case read; the middleware redirect keeps the
 * requested route, and this guard is the server-side backstop. The admin API
 * issues this session only after the one-time code, so a usable session already
 * carries the second-factor precondition.
 */
export default async function ConsoleLayout({
  children,
}: Readonly<{ children: ReactNode }>) {
  const staff = await currentStaff();
  if (staff === null) redirect(adminSignInPathFor("/admin", ""));

  return (
    <ConsoleShell
      displayName={staff.displayName}
      role={staff.role}
      capabilities={staff.capabilities}
      signOut={signOutStaffAction}
    >
      {children}
    </ConsoleShell>
  );
}
