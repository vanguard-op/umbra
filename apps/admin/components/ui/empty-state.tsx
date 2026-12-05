import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface EmptyStateProps {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}

/** Quiet empty state: one explanation and the single action the screen declares. */
export function EmptyState({ title, children, action, className }: EmptyStateProps) {
  return (
    <section className={cx("flex flex-col items-center gap-4 px-4 py-8 text-center", className)}>
      <h2 className="font-display text-heading-2 text-text-primary">{title}</h2>
      {children === undefined ? null : (
        <div className="max-w-prose text-body text-text-secondary">{children}</div>
      )}
      {action === undefined ? null : <div className="pt-2">{action}</div>}
    </section>
  );
}
