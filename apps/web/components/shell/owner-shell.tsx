import Link from "next/link";
import type { ReactNode } from "react";

import { getMessages } from "../../lib/messages";

import { OwnerNav } from "./owner-nav";

export interface OwnerShellProps {
  /** The owner's display name from the session projection; never an email. */
  displayName: string;
  locale?: string;
  children: ReactNode;
}

/**
 * Chrome for the authenticated owner routes (owned by the `(owner)` route group in a screen task).
 *
 * Mobile keeps a top bar and a bottom navigation bar; tablet and desktop use a persistent side rail.
 * The shell owns navigation so a page never re-creates it, and the skip link is the first focusable
 * element on every screen.
 */
export function OwnerShell({ displayName, locale, children }: OwnerShellProps) {
  const messages = getMessages(locale);

  return (
    <div className="min-h-svh bg-surface text-text-primary">
      <a
        href="#owner-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-3 focus:py-2 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        {messages.shell.skipToContent}
      </a>

      <div className="tablet:flex tablet:min-h-svh">
        {/*
         * Screen 8 keeps its focus on the latest message, so the rail must stay reachable while a
         * long thread scrolls. Sticky at the viewport top on tablet and desktop (branding.md's
         * responsive posture); the mobile bottom bar is its own fixed chrome and is unchanged.
         */}
        <aside className="hidden tablet:sticky tablet:top-0 tablet:flex tablet:h-svh tablet:w-64 tablet:shrink-0 tablet:flex-col tablet:self-start tablet:overflow-y-auto tablet:border-r tablet:border-border tablet:bg-surface-secondary tablet:px-4 tablet:py-6">
          <Link
            href="/home"
            className="rounded-sm font-display text-heading-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            Umbra
          </Link>
          <div className="mt-4">
            <p className="font-body text-caption text-text-secondary">
              {messages.shell.signedInAs}
            </p>
            <p className="truncate font-body text-label font-medium text-text-primary">
              {displayName}
            </p>
          </div>
          <OwnerNav variant="rail" />
        </aside>

        <div className="flex min-h-svh flex-1 flex-col">
          <header className="flex items-center justify-between gap-4 border-b border-border px-4 py-4 tablet:hidden">
            <Link
              href="/home"
              className="rounded-sm font-display text-heading-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
            >
              Umbra
            </Link>
            <Link
              href="/settings"
              className="flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label text-text-secondary hover:bg-ink-200 hover:text-text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
            >
              {messages.navigation.settings}
            </Link>
          </header>

          <main
            id="owner-main"
            tabIndex={-1}
            className="flex-1 px-4 pb-8 pt-6 tablet:px-6 tablet:pb-8"
          >
            {children}
          </main>

          <div className="fixed inset-x-0 bottom-0 border-t border-border bg-surface px-2 py-2 tablet:hidden">
            <OwnerNav variant="bottom" />
          </div>
        </div>
      </div>
    </div>
  );
}
