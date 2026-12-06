import { Skeleton } from "../../../../components/primitives";

import { requestsCopy } from "../copy";

/** A skeleton request card, with the consent choice taking its final height (Screen 10 → Loading). */
export default function FriendRequestsLoading() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {requestsCopy.loading}
      </p>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-28" />
        <Skeleton shape="text" className="h-8 w-56" />
        <Skeleton shape="text" className="w-80 max-w-full" />
      </div>

      <div className="flex flex-col gap-5 rounded-md border border-border p-5" aria-hidden="true">
        <div className="flex items-center gap-3">
          <Skeleton shape="circle" className="size-button-height" />
          <div className="flex flex-col gap-2">
            <Skeleton shape="text" className="w-56" />
            <Skeleton shape="text" className="w-72 max-w-full" />
          </div>
        </div>
        <div className="flex flex-col gap-2">
          {[0, 1, 2].map((option) => (
            <Skeleton key={option} shape="block" className="h-16 w-full" />
          ))}
        </div>
        <div className="flex justify-end gap-2">
          <Skeleton shape="block" className="w-32" />
          <Skeleton shape="block" className="w-44" />
        </div>
      </div>
    </div>
  );
}
