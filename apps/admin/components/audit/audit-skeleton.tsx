import { Skeleton } from "../ui/skeleton";

/** Screen 22 loading: the tray, export line, lead entry, and time gutter hold their shape. */
export function AuditSkeleton() {
  return (
    <div
      className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8"
      aria-busy="true"
      aria-label="Loading audit log"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Skeleton className="h-3 w-32" />
          <Skeleton className="mt-2 h-8 w-44" />
          <Skeleton className="mt-3 h-4 w-72" />
        </div>
        <Skeleton className="h-3 w-28" />
      </div>

      <div className="mt-4 border-y border-border py-4">
        <Skeleton className="h-3 w-28" />
        <div className="mt-3 grid gap-3 tablet:grid-cols-2 desktop:grid-cols-3">
          {[0, 1, 2].map((index) => (
            <Skeleton key={index} className="h-12 w-full" />
          ))}
        </div>
        <div className="mt-3 grid gap-3 tablet:grid-cols-2 desktop:grid-cols-3">
          {[0, 1, 2].map((index) => (
            <Skeleton key={index} className="h-12 w-full" />
          ))}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
        <Skeleton className="h-3 w-48" />
        <Skeleton className="h-10 w-28" />
      </div>

      <div className="mt-5 border-y border-l-2 border-border border-l-dusk-700 bg-surface-secondary py-5 pl-4 pr-4 tablet:pl-5">
        <Skeleton className="h-3 w-44" />
        <Skeleton className="mt-3 h-8 w-1/2" />
        <Skeleton className="mt-3 h-6 w-2/3" />
        <Skeleton className="mt-4 h-3 w-56" />
      </div>

      <div className="mt-5">
        <Skeleton className="h-3 w-24" />
        <div className="mt-3 flex flex-col gap-3">
          {[0, 1, 2, 3].map((index) => (
            <div key={index} className="border-b border-border py-4">
              <div className="flex flex-wrap items-center gap-3">
                <Skeleton className="h-3 w-28" />
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-5 w-20" />
              </div>
              <Skeleton className="mt-2 h-3 w-2/3" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
