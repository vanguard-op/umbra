import { Button, Card, Skeleton } from "../../../../components/primitives";

import { actionDetailCopy } from "../copy";

/**
 * Route fallback for Screen 16 while the action is in flight: skeleton cards and a disabled Undo,
 * so the control appears in its final place without offering a write before the record arrives.
 */
export default function ActionDetailLoading() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8" aria-busy="true">
      <p className="sr-only" role="status" aria-live="polite">
        {actionDetailCopy.loading}
      </p>

      <div className="flex flex-col gap-5" aria-hidden="true">
        <Skeleton shape="text" className="h-4 w-32" />
        <Skeleton shape="text" className="h-8 w-48" />
      </div>

      <div aria-hidden="true">
        <Card className="flex flex-col gap-5 border-dusk-300 p-5 tablet:p-6 desktop:p-8">
          <div className="flex items-center justify-between gap-3">
            <div className="flex gap-2">
              <Skeleton shape="block" className="h-7 w-24 rounded-sm" />
              <Skeleton shape="block" className="h-7 w-28 rounded-sm" />
            </div>
            <Skeleton shape="text" className="w-36" />
          </div>
          <Skeleton shape="block" className="h-9 w-3/4" />
          <div className="grid grid-cols-1 gap-4 phablet:grid-cols-2 desktop:grid-cols-3">
            {[0, 1, 2, 3, 4, 5].map((index) => (
              <div key={index} className="flex flex-col gap-1">
                <Skeleton shape="text" className="w-24" />
                <Skeleton shape="text" className="w-32" />
              </div>
            ))}
          </div>
          <Skeleton shape="block" className="h-button-height w-48" />
        </Card>
      </div>

      <div aria-hidden="true">
        <Card className="flex flex-col gap-4">
          <Skeleton shape="text" className="h-6 w-24" />
          <Skeleton shape="text" className="w-full max-w-lg" />
          <Button variant="primary" disabled>
            {actionDetailCopy.undo.action}
          </Button>
        </Card>
      </div>

      <div aria-hidden="true">
        <Card tone="secondary" className="flex flex-col gap-4">
          <Skeleton shape="text" className="h-6 w-48" />
          {[0, 1].map((index) => (
            <div key={index} className="flex flex-col gap-2 border-t border-border pt-4 first:border-t-0 first:pt-0">
              <Skeleton shape="block" className="h-6 w-24 rounded-sm" />
              <Skeleton shape="text" className="w-full max-w-md" />
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}
