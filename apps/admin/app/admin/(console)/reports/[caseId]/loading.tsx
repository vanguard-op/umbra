import { Card, Skeleton, SkeletonText } from "../../../../../components/ui";

/**
 * Declared loading state (Screen 21, Loading): skeleton cards and a disabled
 * action area matching the final geometry, announced politely.
 */
export default function CaseLoading() {
  return (
    <div className="flex flex-col gap-6" aria-busy="true">
      <span role="status" className="sr-only">
        Loading the case.
      </span>

      <Skeleton className="h-4 w-40" />

      <Card>
        <div className="flex flex-col gap-3">
          <Skeleton className="h-7 w-48" />
          <SkeletonText lines={2} />
          <Skeleton className="h-4 w-64" />
        </div>
      </Card>

      <div className="grid gap-6 desktop:grid-cols-3 desktop:items-start">
        <div className="desktop:col-span-2">
          <Card>
            <div className="flex flex-col gap-4">
              <Skeleton className="h-6 w-32" />
              <Skeleton className="h-24 w-full" />
              <Skeleton className="h-24 w-full" />
            </div>
          </Card>
        </div>
        <div className="flex flex-col gap-4">
          <Card>
            <SkeletonText lines={4} />
          </Card>
          <Card>
            <SkeletonText lines={3} />
          </Card>
        </div>
      </div>
    </div>
  );
}
