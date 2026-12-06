import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export type AlertTone = "info" | "success" | "warning" | "danger";

const TONE: Readonly<Record<AlertTone, string>> = {
  info: "border-dusk-300 bg-dusk-100 text-text-primary",
  success: "border-sage-300 bg-sage-100 text-text-primary",
  warning: "border-clay-300 bg-clay-100 text-text-primary",
  danger: "border-crimson-300 bg-crimson-100 text-text-primary",
};

const TITLE: Readonly<Record<AlertTone, string>> = {
  info: "text-dusk-700",
  success: "text-sage-700",
  warning: "text-clay-700",
  danger: "text-crimson-700",
};

export interface AlertProps {
  tone?: AlertTone;
  title?: string;
  live?: "polite" | "assertive" | "off";
  className?: string;
  action?: ReactNode;
  children: ReactNode;
}

/**
 * Inline feedback. `tone` never carries the whole message: every alert has
 * readable copy and an optional title.
 */
export function Alert({
  tone = "info",
  title,
  live,
  className,
  action,
  children,
}: AlertProps) {
  const role =
    live === "assertive" ? "alert" : live === "polite" ? "status" : undefined;
  return (
    <div
      role={role}
      aria-live={live === "off" ? undefined : live}
      className={cx("border-l-2 px-4 py-3", TONE[tone], className)}
    >
      {title !== undefined ? (
        <p className={cx("text-label font-medium", TITLE[tone])}>{title}</p>
      ) : null}
      <div className="text-body text-text-primary">{children}</div>
      {action !== undefined ? <div className="mt-3">{action}</div> : null}
    </div>
  );
}
