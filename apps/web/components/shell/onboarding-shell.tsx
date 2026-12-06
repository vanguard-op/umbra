import type { ReactNode } from "react";

import { SkipLink } from "./skip-link";
import {
  OnboardingHeader,
  type OnboardingStepChrome,
} from "./onboarding-header";

export interface OnboardingShellLabels {
  readonly skipToContent: string;
  readonly back: string;
}

export interface OnboardingShellProps {
  readonly steps: readonly OnboardingStepChrome[];
  readonly labels: OnboardingShellLabels;
  readonly children: ReactNode;
}

/** Authenticated pre-shell: step chrome above one focused column, no app navigation yet. */
export function OnboardingShell({ steps, labels, children }: OnboardingShellProps) {
  return (
    <div className="flex min-h-svh flex-col bg-surface text-text-primary">
      <SkipLink label={labels.skipToContent} />
      <OnboardingHeader steps={steps} backLabel={labels.back} />
      <main
        id="main-content"
        tabIndex={-1}
        className="mx-auto w-full max-w-4xl flex-1 px-4 py-6 focus:outline-none tablet:px-6 tablet:py-7 desktop:py-8"
      >
        {children}
      </main>
    </div>
  );
}
