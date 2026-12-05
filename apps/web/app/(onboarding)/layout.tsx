import type { ReactNode } from "react";

import { getOnboardingCopy } from "../(public)/onboarding-copy";

/**
 * Authenticated onboarding surface (Screens 4–5). Middleware already redirects a signed-out visitor;
 * each page repeats the session check on the server so a direct server render cannot skip it. The
 * group deliberately has no owner shell: onboarding runs before Home and its navigation.
 */
export default function OnboardingFlowLayout({ children }: { children: ReactNode }) {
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
