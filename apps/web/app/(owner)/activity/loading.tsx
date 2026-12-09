import { Card, Skeleton } from "../../../components/primitives";

import { actionLogCopy } from "./copy";

/**
 * Route fallback for Screen 15 while the action list is in flight. It holds the final layout:
 * the latest-action card, the filter rows, and rows with badge placeholders.
 */
export default function ActivityLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {actionLogCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="h-4 w-28" />
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="h-8 w-48" />
          <Skeleton shape="text" className="w-full max-w-xl" />
        </div>
      </div>

      <div aria-hidden="true">
        <Card className="flex flex-col gap-4 border-dusk-300 p-5 tablet:p-6 desktop:p-8">
          <div className="flex items-center justify-between gap-3">
            <Skeleton shape="text" className="w-40" />
            <Skeleton shape="block" className="h-7 w-24 rounded-sm" />
          </div>
          <Skeleton shape="block" className="h-9 w-3/4" />
          <div className="flex flex-wrap gap-3">
            <Skeleton shape="block" className="h-6 w-20 rounded-sm" />
            <Skeleton shape="block" className="h-6 w-24 rounded-sm" />
            <Skeleton shape="text" className="w-32" />
          </div>
        </Card>
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <div className="flex flex-wrap gap-2">
          {[0, 1, 2, 3, 4].map((index) => (
            <Skeleton key={index} shape="block" className="h-11 w-24 rounded-md" />
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          {[0, 1, 2, 3].map((index) => (
            <Skeleton key={index} shape="block" className="h-11 w-28 rounded-md" />
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          {[0, 1, 2, 3, 4].map((index) => (
            <Skeleton key={index} shape="block" className="h-11 w-24 rounded-md" />
          ))}
        </div>
        <div className="flex flex-wrap gap-3">
          <Skeleton shape="block" className="h-input-height w-44 rounded-md" />
          <Skeleton shape="block" className="h-input-height w-44 rounded-md" />
          <Skeleton shape="block" className="h-input-height w-28 rounded-md" />
        </div>
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        {[0, 1, 2, 3, 4].map((index) => (
          <div key={index} className="flex flex-col gap-2 border-b border-border py-4">
            <div className="flex gap-2">
              <Skeleton shape="block" className="h-6 w-20 rounded-sm" />
              <Skeleton shape="text" className="w-24" />
            </div>
            <Skeleton shape="text" className="w-full max-w-lg" />
            <Skeleton shape="text" className="w-52" />
          </div>
        ))}
      </div>
    </div>
  );
}
