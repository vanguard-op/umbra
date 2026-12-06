import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

import { Icon, type IconName } from "./icon";

export type AlertTone = "info" | "success" | "warning" | "error";

const TONE_CLASSES: Record<AlertTone, string> = {
  info: "border-dusk-300 bg-dusk-100 text-dusk-900",
  success: "border-sage-300 bg-sage-100 text-sage-900",
  warning: "border-clay-300 bg-clay-100 text-clay-900",
  error: "border-crimson-300 bg-crimson-100 text-crimson-900",
};

const ICON_TONE_CLASSES: Record<AlertTone, string> = {
  info: "text-dusk-700",
  success: "text-sage-700",
  warning: "text-clay-700",
  error: "text-crimson-700",
};

const ICONS: Record<AlertTone, IconName> = {
  info: "info",
  success: "check-circle",
  warning: "alert",
  error: "alert",
};

export interface AlertProps {
  readonly tone?: AlertTone;
  readonly title?: string;
  readonly children: ReactNode;
  readonly action?: ReactNode;
  readonly className?: string;
}

/**
 * Inline notice beside the region it describes. Errors announce assertively; every other tone is
 * polite, so a screen reader finishes the current sentence first.
 */
export function Alert({ tone = "info", title, children, action, className }: AlertProps) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      aria-live={tone === "error" ? "assertive" : "polite"}
      className={cx("flex gap-3 rounded-md border p-4", TONE_CLASSES[tone], className)}
    >
      <Icon
        name={ICONS[tone]}
        className={cx("mt-1", ICON_TONE_CLASSES[tone])}
      />
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        {title === undefined ? null : <p className="text-label">{title}</p>}
        <div className="text-body">{children}</div>
        {action === undefined ? null : <div className="flex flex-wrap gap-2">{action}</div>}
      </div>
    </div>
  );
}
