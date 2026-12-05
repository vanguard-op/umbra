import type { HTMLAttributes, ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** A card is a reading surface; the caller owns its heading level and semantic wrapper. */
  children: ReactNode;
}

/**
 * Secondary surface at rest. `branding.md` elevates it with the `shadow-1` token in light mode and
 * keeps the `border` token visible in dark mode, where the generated shadow already includes it.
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
