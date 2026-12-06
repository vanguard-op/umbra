import type { ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface SurfaceProps {
  className?: string;
  children: ReactNode;
}

/** A flat plane; elevation is reserved for floating layers. */
export function Surface({ className, children }: SurfaceProps) {
  return <div className={cx("bg-surface", className)}>{children}</div>;
}

/** A bordered plane used sparingly for one dominant block. */
export function Card({ className, children }: SurfaceProps) {
  return (
    <div className={cx("rounded-md border border-border bg-surface", className)}>
      {children}
    </div>
  );
}

export interface SectionProps {
  title: string;
  description?: string | undefined;
  action?: ReactNode | undefined;
  className?: string | undefined;
  children: ReactNode;
}

/** A hairline-delimited section; panels are not nested cards. */
export function Section({
  title,
  description,
  action,
  className,
  children,
}: SectionProps) {
  return (
    <section className={cx("border-t border-border pt-5", className)}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="font-display text-heading-2 text-text-primary">{title}</h2>
          {description !== undefined ? (
            <p className="font-mono text-caption text-text-secondary">{description}</p>
          ) : null}
        </div>
        {action}
      </div>
      <div className="mt-3">{children}</div>
    </section>
  );
}
