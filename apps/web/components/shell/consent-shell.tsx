import Link from "next/link";
import type { ReactNode } from "react";

import { getMessages } from "../../lib/messages";

export interface ConsentShellProps {
  locale?: string;
  children: ReactNode;
}

/**
 * Minimal chrome for the one-off recipient consent route. A recipient arrives from an invite link
 * with no install and possibly no account, so there is no owner navigation and no session bound to
 * the shell; the route task owns the consent screen itself.
 */
export function ConsentShell({ locale, children }: ConsentShellProps) {
  const messages = getMessages(locale);

  return (
    <div className="min-h-svh bg-surface text-text-primary">
      <a
        href="#consent-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-3 focus:py-2 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        {messages.shell.skipToContent}
      </a>
      <header className="px-4 py-6 tablet:px-6">
        <Link
          href="/welcome"
          className="rounded-sm font-display text-heading-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
        >
          Umbra
        </Link>
      </header>
      <main
        id="consent-main"
        tabIndex={-1}
        className="mx-auto w-full max-w-2xl px-4 pb-12 tablet:px-6"
      >
        {children}
      </main>
    </div>
  );
}
