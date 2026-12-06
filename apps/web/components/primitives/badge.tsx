import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

export type BadgeTone = "neutral" | "accent" | "success" | "warning" | "danger";

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: "bg-ink-200 text-ink-700",
  accent: "bg-dusk-100 text-dusk-900",
  success: "bg-sage-100 text-sage-900",
  warning: "bg-clay-100 text-clay-900",
  danger: "bg-crimson-100 text-crimson-900",
};

export interface BadgeProps {
  readonly children: ReactNode;
  readonly tone?: BadgeTone;
  readonly className?: string;
}

/**
 * A short status label. The text carries the meaning; the dot only reinforces the tone, so the
 * badge survives greyscale and colour-vision differences.
 */
export function Badge({ children, tone = "neutral", className }: BadgeProps) {
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1 rounded-sm px-2 py-1 text-caption",
        TONE_CLASSES[tone],
        className,
      )}
    >
      <span aria-hidden="true" className="size-2 rounded-full bg-current" />
      {children}
    </span>
  );
}
