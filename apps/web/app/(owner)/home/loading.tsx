import { Card, Skeleton } from "../../../components/primitives";

import { homeCopy } from "./copy";

/**
 * Route fallback for Screen 6 while the first read is in flight. Every block keeps the shape of
 * the section it becomes, so the page does not jump when the data arrives.
 */
export default function HomeLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {homeCopy.loading}
      </p>

      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton shape="text" className="h-8 w-56" />
        <Skeleton shape="text" className="w-72" />
      </div>

      <div aria-hidden="true">
        <Card className="flex flex-col gap-4 p-5 tablet:p-6 desktop:p-8">
          <Skeleton shape="text" className="w-40" />
          <Skeleton shape="block" className="h-10 w-3/4" />
          <div className="flex flex-wrap gap-3">
            <Skeleton shape="block" className="w-24" />
            <Skeleton shape="block" className="w-24" />
            <Skeleton shape="block" className="w-32" />
          </div>
          <Skeleton shape="block" className="h-button-height w-44" />
        </Card>
      </div>

      <div aria-hidden="true">
        <Card tone="secondary" className="flex flex-col gap-3">
          <Skeleton shape="text" className="w-24" />
          <Skeleton shape="text" className="w-48" />
          <Skeleton shape="text" className="w-full max-w-md" />
          <Skeleton shape="block" className="h-button-height w-44" />
        </Card>
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        {[0, 1, 2].map((row) => (
          <div key={row} className="flex flex-col gap-2 border-b border-border py-4">
            <Skeleton shape="text" className="w-48" />
            <Skeleton shape="text" className="w-full max-w-md" />
          </div>
        ))}
      </div>

      <div aria-hidden="true">
        <Card tone="secondary" className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Skeleton shape="text" className="w-32" />
            <Skeleton shape="text" className="w-64" />
            <Skeleton shape="text" className="w-48" />
          </div>
          <div className="grid gap-5 phablet:grid-cols-3">
            {[0, 1, 2].map((group) => (
              <div key={group} className="flex flex-col gap-2">
                <Skeleton shape="text" className="w-24" />
                <Skeleton shape="text" className="w-full" />
                <Skeleton shape="text" className="w-3/4" />
              </div>
            ))}
          </div>
          <div className="flex gap-3">
            <Skeleton shape="block" className="h-10 w-32" />
            <Skeleton shape="block" className="h-10 w-40" />
          </div>
        </Card>
      </div>
    </div>
  );
}
