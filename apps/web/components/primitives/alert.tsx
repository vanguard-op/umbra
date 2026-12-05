import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export type AlertTone = "info" | "success" | "warning" | "danger";

const TONE_CLASSES: Readonly<Record<AlertTone, string>> = {
  info: "border-border bg-ink-200 text-text-primary",
  success: "border-sage-300 bg-sage-100 text-sage-900",
  warning: "border-clay-300 bg-clay-100 text-clay-900",
  danger: "border-crimson-300 bg-crimson-100 text-crimson-900",
};

export interface AlertProps {
  tone?: AlertTone;
  title: string;
  children?: ReactNode;
  /** A retry or recovery control supplied by the screen; the alert never invents its label. */
  action?: ReactNode;
  className?: string;
}

/**
 * Inline message that sits beside the region it describes. A danger alert is announced
 * immediately; the other tones are polite status messages, so a validation error interrupts while a
 * background success does not.
 */
export function Alert({ tone = "info", title, children, action, className }: AlertProps) {
  return (
    <div
      role={tone === "danger" ? "alert" : "status"}
      className={cx("rounded-md border p-4", TONE_CLASSES[tone], className)}
    >
      <p className="font-body text-label font-medium">{title}</p>
      {children === undefined ? null : <div className="mt-1 text-body">{children}</div>}
      {action === undefined ? null : <div className="mt-3 flex flex-wrap gap-2">{action}</div>}
    </div>
  );
}
