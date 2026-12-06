import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export type BadgeTone =
  | "neutral"
  | "accent"
  | "success"
  | "warning"
  | "danger";

const TONE: Readonly<Record<BadgeTone, string>> = {
  neutral: "bg-ink-200 text-text-secondary",
  accent: "bg-dusk-100 text-dusk-700",
  success: "bg-sage-100 text-sage-700",
  warning: "bg-clay-100 text-clay-700",
  danger: "bg-crimson-100 text-crimson-700",
};

const DOT: Readonly<Record<BadgeTone, string>> = {
  neutral: "bg-text-secondary",
  accent: "bg-dusk-500",
  success: "bg-sage-500",
  warning: "bg-clay-500",
  danger: "bg-crimson-500",
};

export interface BadgeProps {
  tone?: BadgeTone;
  dot?: boolean;
  className?: string;
  children: ReactNode;
}

/**
 * Labels carry meaning on their own; the dot reinforces tone without being the
 * only carrier (NFR-030 colour independence).
 */
export function Badge({
  tone = "neutral",
  dot = false,
  className,
  children,
}: BadgeProps) {
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1 rounded-sm px-2 py-1 text-caption font-medium",
        TONE[tone],
        className,
      )}
    >
      {dot ? (
        <span aria-hidden="true" className={cx("size-1 rounded-full", DOT[tone])} />
      ) : null}
      {children}
    </span>
  );
}
