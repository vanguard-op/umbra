import type { ReactNode } from "react";

import { getOnboardingCopy } from "./onboarding-copy";

/**
 * Signed-out flow surface (Screens 1–3). There is no app shell here: Welcome owns its hero and the
 * two step screens own their app bar. The skip link is the first focusable element on every screen.
 */
export default function PublicFlowLayout({ children }: { children: ReactNode }) {
  const copy = getOnboardingCopy();

  return (
    <div className="min-h-svh bg-surface text-text-primary">
      <a
        href="#flow-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-3 focus:py-2 focus:text-label focus:text-text-primary focus:shadow-2"
      >
        {copy.common.skipToContent}
      </a>
      {children}
    </div>
  );
}
