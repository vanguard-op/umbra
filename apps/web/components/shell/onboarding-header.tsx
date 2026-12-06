"use client";

import { usePathname, useRouter } from "next/navigation";

import { cx } from "@/lib/cn";

import { BrandMark } from "./brand";
import { focusRing } from "../primitives/focus";
import { Icon } from "../primitives/icon";

export interface OnboardingStepChrome {
  readonly path: string;
  readonly name: string;
  readonly count: string;
}

export interface OnboardingHeaderProps {
  readonly steps: readonly OnboardingStepChrome[];
  readonly backLabel: string;
}

const ACTION_CLASSES = cx(
  "inline-flex min-h-button-height items-center gap-1 rounded-md px-2 text-label text-text-secondary transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary hover:text-text-primary",
  focusRing,
);

/**
 * Step chrome for the authenticated onboarding routes. Back uses the browser history so it can
 * leave the flow the way the owner arrived; a deep link with no history lands on Home.
 */
export function OnboardingHeader({ steps, backLabel }: OnboardingHeaderProps) {
  const pathname = usePathname();
  const router = useRouter();
  const step = steps.find(
    (entry) => pathname === entry.path || pathname.startsWith(`${entry.path}/`),
  );

  return (
    <header className="border-b border-border bg-surface">
      <div className="mx-auto flex w-full max-w-4xl items-center gap-3 px-4 py-2 tablet:px-6">
        <button
          type="button"
          className={cx(ACTION_CLASSES, "shrink-0")}
          onClick={() => {
            if (window.history.length > 1) {
              router.back();
            } else {
              router.push("/home");
            }
          }}
        >
          <Icon name="chevron-left" size="sm" />
          <span>{backLabel}</span>
        </button>

        <div className="flex min-w-0 flex-1 items-center justify-center gap-2">
          <BrandMark size="sm" className="text-dusk-700" />
          {step === undefined ? null : (
            <span className="truncate text-label text-text-primary">{step.name}</span>
          )}
        </div>

        <p className="shrink-0 font-mono text-caption text-text-secondary">
          {step?.count ?? ""}
        </p>
      </div>
    </header>
  );
}
