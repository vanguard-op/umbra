import { Skeleton } from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";

/** A message skeleton with the disclosure banner already in place (Screen 8 → Loading). */
export default function ThreadLoading() {
  return (
    <div
      className="mx-auto flex w-full max-w-3xl flex-col gap-6"
      aria-busy="true"
    >
      <p className="sr-only" role="status" aria-live="polite">
        {threadCopy.loading.label}
      </p>

      <div className="flex flex-col gap-3 border-b border-border pb-4" aria-hidden="true">
        <div className="flex items-center justify-between">
          <Skeleton shape="text" className="w-32" />
          <Skeleton shape="block" className="size-button-height" />
        </div>
        <Skeleton shape="text" className="h-8 w-56" />
      </div>

      <Skeleton shape="block" className="h-20 w-full" />

      <div className="flex flex-col gap-6" aria-hidden="true">
        {[0, 1, 2].map((group) => (
          <div key={group} className="flex flex-col gap-2 border-l-2 border-border pl-4">
            <Skeleton shape="text" className="w-40" />
            <Skeleton shape="text" className="w-full max-w-lg" />
            <Skeleton shape="text" className="w-3/4 max-w-md" />
          </div>
        ))}
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="block" className="h-input-height w-full" />
        <Skeleton shape="block" className="h-button-height w-32" />
      </div>
    </div>
  );
}
