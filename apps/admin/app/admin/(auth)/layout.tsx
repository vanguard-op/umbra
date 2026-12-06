import type { ReactNode } from "react";

import { BrandMark } from "../../../components/console/brand-mark";

/**
 * The unauthenticated shell for Screen 19: a full-height editorial split. The
 * dusk panel carries the product and its promise; the paper panel carries the
 * sign-in state machine and a quiet security footline. No console navigation.
 */
export default function AuthLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <div className="min-h-svh bg-surface text-text-primary tablet:grid tablet:grid-cols-5">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-4 focus:py-3 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        Skip to content
      </a>

      <aside className="flex flex-col justify-between gap-7 bg-dusk-900 px-5 py-6 text-dusk-100 dark:bg-dusk-100 dark:text-dusk-900 tablet:col-span-2 tablet:px-6 tablet:py-8 desktop:px-8 desktop:py-10">
        <span className="inline-flex items-center gap-3">
          <BrandMark size="lg" />
          <span className="font-display text-heading-1 leading-none">Umbra</span>
        </span>

        <div>
          <p className="font-mono text-caption uppercase tracking-wide text-dusk-300 dark:text-dusk-500">
            Trust &amp; Safety
          </p>
          <p className="mt-3 max-w-sm font-display text-display-2">
            Your shadow, in the room.
          </p>
          <p className="mt-4 max-w-sm text-body text-dusk-300 dark:text-dusk-500">
            A quiet desk for the people who keep Umbra safe. Read the case, weigh
            the context, and decide with a reason.
          </p>
        </div>

        <p className="max-w-sm border-t border-dusk-700 pt-4 text-caption text-dusk-300 dark:border-dusk-300 dark:text-dusk-500">
          Staff access only. Sign-in attempts and every console decision are
          audited.
        </p>
      </aside>

      <main
        id="main"
        className="flex min-h-svh flex-col px-4 py-8 tablet:col-span-3 tablet:px-8 tablet:py-10 desktop:px-12"
      >
        <div className="flex w-full max-w-md flex-1 flex-col justify-center self-center">
          {children}
        </div>
        <p className="mx-auto mt-8 w-full max-w-md border-t border-border pt-4 text-caption text-text-secondary">
          If you cannot sign in, contact the duty Trust &amp; Safety lead.
        </p>
      </main>
    </div>
  );
}
