import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface EmptyStateProps {
  title: string;
  description: string;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cx(
        "flex max-w-2xl flex-col items-start gap-3 border-y border-l-2 border-border border-l-dusk-500 py-6 pl-4 pr-4",
        className,
      )}
    >
      <div>
        <h2 className="font-display text-heading-2 text-text-primary">{title}</h2>
        <p className="mt-1 max-w-prose text-body text-text-secondary">{description}</p>
      </div>
      {action}
    </div>
  );
}
