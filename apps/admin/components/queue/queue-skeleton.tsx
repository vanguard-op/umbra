import { Skeleton } from "../ui/skeleton";

/** Screen 20 loading state: the strip, lead panel, and ledger in final geometry. */
export function QueueSkeleton() {
  return (
    <div className="flex flex-col gap-6" aria-busy="true" aria-label="Loading case queue">
      <div className="grid grid-cols-3 divide-x divide-border border-y border-border">
        {[0, 1, 2].map((index) => (
          <div key={index} className="px-3 py-4 tablet:px-4">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="mt-2 h-8 w-12" />
          </div>
        ))}
      </div>

      <div className="border-y border-l-2 border-border border-l-dusk-700 bg-surface-secondary py-5 pl-4 pr-4 tablet:pl-5">
        <Skeleton className="h-3 w-40" />
        <Skeleton className="mt-3 h-8 w-2/3" />
        <Skeleton className="mt-3 h-4 w-full" />
        <Skeleton className="mt-2 h-4 w-5/6" />
        <Skeleton className="mt-4 h-3 w-48" />
        <Skeleton className="mt-4 h-10 w-32" />
      </div>

      <div>
        <Skeleton className="h-3 w-24" />
        <div className="mt-3 flex flex-col gap-3">
          {[0, 1, 2, 3].map((index) => (
            <div
              key={index}
              className="flex flex-wrap items-center gap-3 border-b border-border py-3"
            >
              <Skeleton className="h-3 w-10" />
              <Skeleton className="h-4 w-28" />
              <Skeleton className="h-5 w-24" />
              <Skeleton className="h-5 w-20" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
