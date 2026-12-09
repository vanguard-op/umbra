import { Card, Skeleton } from "../../../components/primitives";

import { digestCopy } from "./copy";

/**
 * Route fallback for Screen 27 while the digest and its live targets load. It holds the final
 * layout: the period line, the waiting-approval group, and the quieter category groups
 * (Screen 27 → Loading).
 */
export default function DigestLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {digestCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="h-4 w-28" />
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="h-8 w-44" />
          <Skeleton shape="text" className="w-full max-w-lg" />
        </div>
      </div>

      <div className="flex flex-wrap items-baseline justify-between gap-4" aria-hidden="true">
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="w-16" />
          <Skeleton shape="text" className="h-7 w-64" />
        </div>
        <Skeleton shape="text" className="w-32" />
      </div>

      <div aria-hidden="true">
        <Card tone="secondary" className="flex flex-col gap-4">
          <div className="flex items-baseline justify-between gap-3">
            <Skeleton shape="text" className="w-36" />
            <Skeleton shape="text" className="w-16" />
          </div>
          {[0, 1].map((row) => (
            <div key={row} className="flex flex-col gap-2 border-b border-border py-4 last:border-b-0">
              <Skeleton shape="text" className="h-6 w-3/4" />
              <Skeleton shape="text" className="w-40" />
              <Skeleton shape="text" className="w-24" />
            </div>
          ))}
        </Card>
      </div>

      {[0, 1].map((group) => (
        <div key={group} className="flex flex-col gap-3" aria-hidden="true">
          <div className="flex items-baseline justify-between gap-3">
            <Skeleton shape="text" className="h-6 w-40" />
            <Skeleton shape="text" className="w-16" />
          </div>
          {[0, 1].map((row) => (
            <div key={row} className="flex flex-col gap-2 border-b border-border py-4">
              <Skeleton shape="text" className="w-full max-w-md" />
              <Skeleton shape="text" className="w-32" />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
