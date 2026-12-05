import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export type BadgeTone = "neutral" | "accent" | "success" | "warning" | "danger";

const TONE_CLASSES: Readonly<Record<BadgeTone, string>> = {
  neutral: "bg-ink-200 text-text-secondary",
  accent: "bg-dusk-100 text-dusk-700",
  success: "bg-sage-100 text-sage-900",
  warning: "bg-clay-100 text-clay-900",
  danger: "bg-crimson-100 text-crimson-900",
};

export interface BadgeProps {
  tone?: BadgeTone;
  /** An icon or short label that repeats the meaning, so colour is never the only carrier. */
  icon?: ReactNode;
  children: ReactNode;
  className?: string;
}

/** Small status pill. Tone colours are descriptive; the text or icon carries the meaning. */
export function Badge({ tone = "neutral", icon, children, className }: BadgeProps) {
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1 rounded-sm px-2 py-1 font-body text-caption font-medium",
        TONE_CLASSES[tone],
        className,
      )}
    >
      {icon === undefined ? null : (
        <span aria-hidden="true" className="inline-flex">
          {icon}
        </span>
      )}
      {children}
    </span>
  );
}
