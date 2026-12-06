import { cx } from "@/lib/cn";

export type SkeletonShape = "text" | "block" | "circle";

const SHAPE_CLASSES: Record<SkeletonShape, string> = {
  text: "h-4 rounded-sm",
  block: "h-6 rounded-md",
  circle: "size-6 rounded-full",
};

export interface SkeletonProps {
  readonly shape?: SkeletonShape;
  readonly className?: string;
}

/**
 * Loading placeholder in the shape of the final layout. It is decorative; the region carries its
 * own loading announcement.
 */
export function Skeleton({ shape = "block", className }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cx(
        "animate-pulse bg-ink-200 motion-reduce:animate-none",
        SHAPE_CLASSES[shape],
        className,
      )}
    />
  );
}
