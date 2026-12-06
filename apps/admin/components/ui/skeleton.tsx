import { cx } from "../../lib/cn";

export interface SkeletonProps {
  className?: string;
}

/**
 * A quiet placeholder shaped like the block it replaces. Reduced-motion users
 * get the same geometry without the pulse.
 */
export function Skeleton({ className }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cx("rounded-sm bg-ink-200 motion-safe:animate-pulse", className)}
    />
  );
}
