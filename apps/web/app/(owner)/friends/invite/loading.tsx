import { Skeleton } from "../../../../components/primitives";

import { inviteCopy } from "../copy";

/** The link field's skeleton with Copy disabled while the route loads (Screen 11 → Loading). */
export default function InviteFriendLoading() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {inviteCopy.loading}
      </p>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-28" />
        <Skeleton shape="text" className="h-8 w-56" />
        <Skeleton shape="text" className="w-80 max-w-full" />
      </div>

      <div className="flex flex-col gap-4" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        <Skeleton shape="block" className="h-input-height w-full" />
        <div className="flex gap-2">
          <Skeleton shape="block" className="w-32" />
          <Skeleton shape="block" className="w-24" />
        </div>
      </div>

      <div className="flex flex-col gap-3 border-t border-border pt-6" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        <Skeleton shape="block" className="h-input-height w-full" />
        <Skeleton shape="block" className="h-button-height w-40" />
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        <Skeleton shape="text" className="w-full max-w-md" />
        <Skeleton shape="text" className="w-full max-w-sm" />
      </div>
    </div>
  );
}
