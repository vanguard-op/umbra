import { Skeleton } from "../../../../components/primitives";

import { groupsCopy } from "../copy";

/** Screen 25 loading: the header and group rows keep their final proportions. */
export default function FriendGroupsLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {groupsCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="w-36" />
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="h-8 w-40" />
          <Skeleton shape="text" className="w-80 max-w-full" />
        </div>
      </div>

      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        <ul className="flex flex-col border-t border-border">
          {[0, 1, 2].map((row) => (
            <li
              key={row}
              className="flex items-center justify-between gap-4 border-b border-border py-4"
            >
              <Skeleton shape="text" className="w-48" />
              <Skeleton shape="text" className="w-24" />
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
