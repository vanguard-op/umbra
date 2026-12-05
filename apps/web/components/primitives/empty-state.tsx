import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface EmptyStateProps {
  title: string;
  children?: ReactNode;
  /** The single action the screen names for this empty condition. */
  action?: ReactNode;
  /** A ledger illustration for this screen; omitted when the ledger declares none. */
  illustration?: ReactNode;
  className?: string;
}

/** Quiet empty state: one explanation, one action, and the screen's declared illustration. */
export function EmptyState({
  title,
  children,
  action,
  illustration,
  className,
}: EmptyStateProps) {
  return (
    <section
      className={cx("flex flex-col items-center gap-4 px-4 py-8 text-center", className)}
    >
      {illustration === undefined ? null : <div aria-hidden="true">{illustration}</div>}
      <h2 className="font-display text-heading-2 text-text-primary">{title}</h2>
      {children === undefined ? null : (
        <div className="max-w-prose text-body text-text-secondary">{children}</div>
      )}
      {action === undefined ? null : <div className="pt-2">{action}</div>}
    </section>
  );
}
