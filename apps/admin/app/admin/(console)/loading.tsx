import { QueueSkeleton } from "../../../components/queue/queue-skeleton";
import { Skeleton } from "../../../components/ui/skeleton";

/** Screen 20 loading: the header, tray, and queue settle into their final geometry. */
export default function DashboardLoading() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Skeleton className="h-3 w-24" />
          <Skeleton className="mt-2 h-8 w-40" />
          <Skeleton className="mt-3 h-4 w-64" />
        </div>
        <Skeleton className="h-3 w-32" />
      </div>
      <div className="mt-4 flex flex-col gap-3 border-y border-border py-4">
        <div className="flex flex-wrap gap-1">
          {[0, 1, 2, 3].map((index) => (
            <Skeleton key={index} className="h-10 w-24" />
          ))}
        </div>
        <div className="grid gap-3 tablet:grid-cols-3">
          {[0, 1, 2].map((index) => (
            <Skeleton key={index} className="h-12 w-full" />
          ))}
        </div>
      </div>
      <div className="mt-5">
        <QueueSkeleton />
      </div>
    </div>
  );
}
