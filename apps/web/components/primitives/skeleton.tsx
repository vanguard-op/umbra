import { cx } from "../../lib/cn";

export interface SkeletonProps {
  className?: string;
}

/**
 * Loading placeholder in the shape of the final layout. Motion is a slow pulse and stops under
 * `prefers-reduced-motion`; screen readers skip it because a live region announces the load state.
 */
export function Skeleton({ className }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cx(
        "animate-pulse rounded-md bg-ink-300/60 motion-reduce:animate-none",
        className,
      )}
    />
  );
}

export interface SkeletonTextProps {
  lines?: number;
  className?: string;
}

export function SkeletonText({ lines = 3, className }: SkeletonTextProps) {
  return (
    <div className={cx("flex flex-col gap-2", className)}>
      {Array.from({ length: lines }, (_, index) => (
        <Skeleton
          key={index}
          className={cx("h-4", index === lines - 1 ? "w-2/3" : "w-full")}
        />
      ))}
    </div>
  );
}
