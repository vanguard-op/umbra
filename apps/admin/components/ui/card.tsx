import type { HTMLAttributes, ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

/**
 * Secondary surface at rest. Elevation comes from the shadow scale in light mode
 * and the generated dark-mode shadow carries the border.
 */
export function Card({ className, children, ...rest }: CardProps) {
  return (
    <div
      {...rest}
      className={cx(
        "rounded-md border border-border bg-surface-secondary p-4 text-text-primary shadow-1",
        className,
      )}
    >
      {children}
    </div>
  );
}
