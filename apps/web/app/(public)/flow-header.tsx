import Link from "next/link";

import { cx } from "../../lib/cn";

import { getOnboardingCopy } from "./onboarding-copy";

export interface FlowHeaderProps {
  /** The step name the app bar announces, from the screen's declared exit order. */
  step: string;
  /** The position in the four-step flow; the welcome screen has no header. */
  stepCount: string;
  /** The previous declared screen. Omitted when the flow has no reachable step behind it. */
  backHref?: string;
  locale?: string;
  className?: string;
}

/**
 * App bar for Screens 2–5: it names the step and offers the declared back path (Screen 2–5
 * Components). The back control is a link, not browser history, so it always returns to the
 * declared previous screen rather than a menu or an external page.
 */
export function FlowHeader({ step, stepCount, backHref, locale, className }: FlowHeaderProps) {
  const copy = getOnboardingCopy(locale);

  return (
    <header className={cx("border-b border-border", className)}>
      <div className="mx-auto flex w-full max-w-5xl items-center justify-between gap-4 px-4 py-3 tablet:px-6">
        <div className="flex min-w-0 items-center gap-3">
          {backHref === undefined ? (
            <span className="font-display text-heading-2 text-text-primary">
              {copy.welcome.name}
            </span>
          ) : (
            <Link
              href={backHref}
              className="flex min-h-12 items-center gap-1 rounded-md px-2 font-body text-label text-text-secondary hover:text-text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
            >
              <span aria-hidden="true" className="text-body-lg leading-none">
                ←
              </span>
              {copy.common.back}
            </Link>
          )}
        </div>
        <p className="truncate font-display text-heading-2 text-text-primary">{step}</p>
        <p className="shrink-0 font-mono text-caption text-text-secondary">{stepCount}</p>
      </div>
    </header>
  );
}
