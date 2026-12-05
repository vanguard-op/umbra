import type { ReactNode } from "react";

import { signOutStaffAction } from "../../app/actions/sign-in";
import { cx } from "../../lib/cn";
import { roleLabel } from "../../lib/server/authorize";
import type { StaffIdentity } from "../../lib/server/session";

import { Button } from "../ui";

export interface ConsoleShellProps {
  staff: StaffIdentity;
  children: ReactNode;
}

/**
 * Chrome for authenticated staff routes (FEAT-014).
 *
 * The staff banner states the signed-in role once. A Support view omits every
 * control it cannot execute and states the role boundary here rather than
 * rendering disabled enforcement buttons. The queue and audit navigation arrive
 * with their screens; this slice ships case detail only.
 */
export function ConsoleShell({ staff, children }: ConsoleShellProps) {
  const role = roleLabel(staff.role);
  const support = staff.role === "support";

  return (
    <div className="min-h-svh bg-surface text-text-primary">
      <a
        href="#admin-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-3 focus:py-2 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        Skip to the case
      </a>

      <header
        className={cx(
          "border-b border-border bg-surface-secondary",
          support ? "border-l-4 border-l-clay-500" : "border-l-4 border-l-dusk-500",
        )}
      >
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-4 px-6 py-4 tablet:px-8">
          <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span className="font-display text-heading-1">Umbra</span>
            <span className="font-mono text-caption text-text-secondary">Staff console</span>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <div className="flex flex-col items-end">
              <span className="font-body text-label font-medium text-text-primary">
                {staff.displayName}
              </span>
              <span className="font-body text-caption text-text-secondary">{role}</span>
            </div>
            <form action={signOutStaffAction}>
              <Button type="submit" variant="ghost">
                Sign out
              </Button>
            </form>
          </div>
        </div>

        {support ? (
          <div className="border-t border-border bg-clay-100">
            <p className="mx-auto w-full max-w-5xl px-6 py-2 font-body text-caption text-clay-900 tablet:px-8">
              Support access is read-only. This view does not offer enforcement decisions.
            </p>
          </div>
        ) : null}
      </header>

      <main id="admin-main" tabIndex={-1} className="mx-auto w-full max-w-5xl px-6 py-8 tablet:px-8">
        {children}
      </main>
    </div>
  );
}
