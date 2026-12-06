import type { ReactNode } from "react";

import type { Capability } from "../../lib/server/authorize";
import { roleLabel } from "../../lib/server/authorize";
import type { StaffRole } from "../../lib/server/session-cookie";
import { Icon } from "../ui/icon";
import { BrandMark } from "./brand-mark";
import { ConsoleBreadcrumb } from "./console-breadcrumb";
import { ConsoleNav } from "./console-nav";

export interface ConsoleShellProps {
  displayName: string;
  role: StaffRole;
  capabilities: readonly Capability[];
  signOut: () => void | Promise<void>;
  children: ReactNode;
}

function initialsFor(displayName: string): string {
  const parts = displayName.trim().split(/\s+/u).filter(Boolean);
  const initials = parts.slice(0, 2).map((part) => part.charAt(0).toUpperCase());
  return initials.join("") || "?";
}

/**
 * The staff shell for Screens 20-22: a dusk spine carrying the desk, its two
 * destinations, and the reviewer's identity, beside a paper workspace. The
 * split is an icon rail on tablet and a labelled sidebar on desktop; the role
 * boundary is a slim statement in the workspace, not a full-width banner.
 */
export function ConsoleShell({
  displayName,
  role,
  capabilities,
  signOut,
  children,
}: ConsoleShellProps) {
  const canEnforce = capabilities.includes("resolve_case");
  const canReadAudit = capabilities.includes("read_case");
  const boundary = canEnforce
    ? "Trust & Safety access. Every decision is audited with your name, role, and reason."
    : "Support access. You can read every case in your region; suspension and hold decisions need a Trust & Safety role.";

  return (
    <div className="grid min-h-svh grid-cols-[auto_minmax(0,1fr)] bg-surface">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-4 focus:py-3 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        Skip to content
      </a>

      <aside className="sticky top-0 flex h-svh w-18 flex-col justify-between border-r border-dusk-700 bg-dusk-900 text-dusk-100 dark:border-dusk-300 dark:bg-dusk-100 dark:text-dusk-900 desktop:w-58">
        <div className="flex flex-col gap-5 px-2 pb-6 pt-3 desktop:px-4 desktop:pt-4">
          <a
            href="/admin"
            aria-label="Umbra staff console"
            className="flex min-h-button-height items-center justify-center gap-3 desktop:justify-start"
          >
            <BrandMark size="lg" />
            <span className="hidden min-w-0 flex-col desktop:flex">
              <span className="font-display text-heading-2 leading-none">Umbra</span>
              <span className="mt-1 text-caption text-dusk-300 dark:text-dusk-500">
                Trust &amp; Safety
              </span>
            </span>
          </a>

          <p className="hidden px-3 font-mono text-caption uppercase tracking-wide text-dusk-300 dark:text-dusk-500 desktop:block">
            Desk
          </p>

          <ConsoleNav canReadAudit={canReadAudit} />
        </div>

        <div className="border-t border-dusk-700 px-2 py-4 dark:border-dusk-300 desktop:px-4">
          <div className="flex items-center justify-center gap-3 desktop:justify-start">
            <span className="flex size-icon-lg items-center justify-center rounded-full bg-dusk-700 font-mono text-caption text-dusk-100 dark:bg-dusk-300 dark:text-dusk-900">
              {initialsFor(displayName)}
            </span>
            <span className="hidden min-w-0 flex-col desktop:flex">
              <span className="truncate text-label">{displayName}</span>
              <span className="truncate text-caption text-dusk-300 dark:text-dusk-500">
                {roleLabel(role)}
              </span>
            </span>
          </div>

          <form
            action={signOut}
            className="mt-3 flex justify-center desktop:justify-start"
          >
            <button
              type="submit"
              aria-label="Sign out"
              title="Sign out"
              className="inline-flex min-h-button-height items-center gap-2 rounded-sm px-2 text-label text-dusk-300 hover:bg-dusk-700 hover:text-dusk-100 dark:text-dusk-500 dark:hover:bg-dusk-300 dark:hover:text-dusk-900 desktop:px-3"
            >
              <Icon name="signout" size="md" />
              <span className="hidden desktop:inline">Sign out</span>
            </button>
          </form>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="border-b border-border">
          <div className="flex items-center justify-between gap-4 px-4 py-2 tablet:px-6">
            <ConsoleBreadcrumb />
            <p className="shrink-0 font-mono text-caption text-text-secondary">
              All times UTC
            </p>
          </div>
          <p className="border-t border-border px-4 py-2 text-caption text-text-secondary tablet:px-6">
            {boundary}
          </p>
        </header>

        <main id="main" tabIndex={-1} className="min-w-0 flex-1 focus:outline-none">
          {children}
        </main>
      </div>
    </div>
  );
}
