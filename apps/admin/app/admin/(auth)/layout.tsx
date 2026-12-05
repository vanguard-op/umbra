import Link from "next/link";
import type { ReactNode } from "react";

/**
 * Unauthenticated shell for staff sign-in (Screen 19): the wordmark and the form,
 * with no navigation. The console chrome appears only after both factors pass.
 */
export default function AdminAuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-svh flex-col bg-surface text-text-primary">
      <header className="flex items-baseline justify-between gap-4 px-6 pt-6 tablet:px-10">
        <Link
          href="/admin/sign-in"
          className="rounded-sm font-display text-heading-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
        >
          Umbra
        </Link>
        <span className="font-mono text-caption text-text-secondary">Staff console</span>
      </header>

      <main className="flex flex-1 items-start justify-center px-6 py-10 tablet:items-center tablet:px-10">
        <div className="w-full max-w-md">{children}</div>
      </main>

      <footer className="px-6 pb-6 tablet:px-10">
        <p className="font-body text-caption text-text-secondary">
          Trust &amp; Safety staff only. Every action is recorded.
        </p>
      </footer>
    </div>
  );
}
