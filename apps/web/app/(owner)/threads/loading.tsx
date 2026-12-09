import { Skeleton } from "../../../components/primitives";

import { conversationsCopy } from "../home/copy";

/** Five skeleton rows in the final list shape (Screen 7 → Screen Loading). */
export default function ConversationsLoading() {
  return (
    <div className="flex flex-col gap-6" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {conversationsCopy.loading}
      </p>

      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton shape="text" className="h-8 w-52" />
        <Skeleton shape="text" className="w-80 max-w-full" />
      </div>

      <div className="flex flex-col gap-4" aria-hidden="true">
        <Skeleton shape="block" className="h-input-height w-full" />
        <div className="flex gap-2">
          <Skeleton shape="block" className="w-24" />
          <Skeleton shape="block" className="w-24" />
          <Skeleton shape="block" className="w-24" />
        </div>
      </div>

      <ul className="flex flex-col border-t border-border">
        {[0, 1, 2, 3, 4].map((row) => (
          <li
            key={row}
            className={
              row === 0
                ? "flex flex-col gap-2 border-b border-border bg-dusk-100 px-3 py-4"
                : "flex flex-col gap-2 border-b border-border py-4"
            }
          >
            {row === 0 ? (
              <div className="flex items-center gap-2">
                <Skeleton shape="text" className="w-20" />
                <Skeleton shape="text" className="w-16" />
              </div>
            ) : null}
            <Skeleton shape="text" className="w-44" />
            <Skeleton shape="text" className="w-full max-w-md" />
            <Skeleton shape="text" className="w-24" />
          </li>
        ))}
      </ul>
    </div>
  );
}
