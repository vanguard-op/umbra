import { Skeleton } from "../../../../../components/primitives";

import { groupEditorCopy } from "../../copy";

/** Screen 26 loading: a skeleton name and skeleton member rows. */
export default function GroupEditorLoading() {
  return (
    <div className="flex flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {groupEditorCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="w-36" />
        <div className="flex flex-col gap-2">
          <Skeleton shape="text" className="h-8 w-48" />
          <Skeleton shape="text" className="w-80 max-w-full" />
        </div>
      </div>

      <div className="flex max-w-2xl flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="w-24" />
        <Skeleton shape="block" className="h-input-height w-full" />
        <Skeleton shape="block" className="w-32" />
      </div>

      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton shape="text" className="h-6 w-32" />
        <ul className="flex flex-col border-t border-border">
          {[0, 1, 2].map((row) => (
            <li
              key={row}
              className="flex items-center justify-between gap-4 border-b border-border py-4"
            >
              <div className="flex flex-col gap-2">
                <Skeleton shape="text" className="w-40" />
                <Skeleton shape="text" className="w-24" />
              </div>
              <Skeleton shape="block" className="w-24" />
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
