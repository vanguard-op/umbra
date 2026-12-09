import { Skeleton } from "../../../components/primitives";

import { friendsCopy } from "./copy";

/** Skeleton rows with badge placeholders (Screen 9 → Loading). */
export default function FriendsLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {friendsCopy.loading}
      </p>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="h-8 w-40" />
        <Skeleton shape="text" className="w-80 max-w-full" />
        <div className="flex gap-2">
          <Skeleton shape="block" className="w-40" />
          <Skeleton shape="block" className="w-36" />
        </div>
      </div>

      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton shape="text" className="w-40" />
        <ul className="flex flex-col border-t border-border">
          {[0, 1, 2, 3].map((row) => (
            <li
              key={row}
              className="flex items-center justify-between gap-4 border-b border-border py-4"
            >
              <div className="flex items-center gap-3">
                <Skeleton shape="circle" className="size-button-height" />
                <div className="flex flex-col gap-2">
                  <Skeleton shape="text" className="w-40" />
                  <Skeleton shape="text" className="w-28" />
                </div>
              </div>
              <div className="flex flex-col items-end gap-2">
                <Skeleton shape="text" className="w-28" />
                <Skeleton shape="text" className="w-40" />
              </div>
            </li>
          ))}
        </ul>
      </div>

      {/* The Group section's own loading shape (Screen 9 → Group section: Loading). */}
      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton shape="text" className="w-28" />
        <ul className="flex flex-col border-t border-border">
          {[0, 1].map((row) => (
            <li
              key={row}
              className="flex items-center justify-between gap-4 border-b border-border py-4"
            >
              <Skeleton shape="text" className="w-40" />
              <Skeleton shape="text" className="w-24" />
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
