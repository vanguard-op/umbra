import { Card, Skeleton } from "../../../../components/primitives";

import { connectionsCopy } from "../copy";

/**
 * Route fallback for Screen 14 while the grants are in flight: three provider cards in the shape
 * the real cards take, so the consent controls do not jump into place when the read arrives.
 */
export default function ConnectionsLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {connectionsCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="h-4 w-32" />
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="h-8 w-48" />
          <Skeleton shape="text" className="w-full max-w-xl" />
        </div>
      </div>

      {[0, 1, 2].map((index) => (
        <div key={index} aria-hidden="true">
          <Card className="flex flex-col gap-4">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex flex-col gap-2">
                <Skeleton shape="text" className="h-6 w-32" />
                <div className="flex gap-2">
                  <Skeleton shape="block" className="h-6 w-24 rounded-sm" />
                  <Skeleton shape="text" className="w-40" />
                </div>
              </div>
              <Skeleton shape="block" className="h-button-height w-28 rounded-md" />
            </div>
            <div className="flex flex-col gap-2 border-t border-border pt-4">
              <Skeleton shape="text" className="w-28" />
              <Skeleton shape="text" className="w-full max-w-md" />
              <Skeleton shape="text" className="w-full max-w-sm" />
            </div>
          </Card>
        </div>
      ))}
    </div>
  );
}
