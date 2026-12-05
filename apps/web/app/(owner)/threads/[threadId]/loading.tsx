import { Skeleton, SkeletonText } from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";

/**
 * Route-level loading state for Screen 8.
 *
 * The skeleton keeps the final shape: the disclosure banner in place, the message column, the
 * approval lane, and the composer. It is not a spinner on an empty canvas.
 */
export default function ThreadLoading() {
  return (
    <div
      role="status"
      aria-busy="true"
      aria-label={threadCopy.loading.label}
      className="mx-auto flex w-full max-w-3xl flex-col gap-4"
    >
      <div className="flex flex-col gap-2">
        <Skeleton className="h-4 w-32" />
        <div className="flex items-center gap-2">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-6 w-16" />
        </div>
      </div>

      <Skeleton className="h-20 w-full" />

      <div className="flex flex-col gap-4">
        <div className="flex justify-start">
          <div className="w-full max-w-prose rounded-lg border border-border bg-surface-secondary p-4">
            <Skeleton className="h-4 w-24" />
            <SkeletonText className="mt-3" lines={3} />
          </div>
        </div>
        <div className="flex justify-end">
          <div className="w-full max-w-prose rounded-lg border border-dusk-300 bg-dusk-100 p-4">
            <Skeleton className="h-4 w-20" />
            <SkeletonText className="mt-3" lines={2} />
          </div>
        </div>
        <div className="flex justify-start">
          <div className="w-full max-w-prose rounded-lg border border-border bg-surface-secondary p-4">
            <Skeleton className="h-4 w-24" />
            <SkeletonText className="mt-3" lines={2} />
          </div>
        </div>
      </div>

      <Skeleton className="h-28 w-full" />
      <Skeleton className="h-32 w-full" />
    </div>
  );
}
