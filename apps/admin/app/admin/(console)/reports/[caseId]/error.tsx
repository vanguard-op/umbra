"use client";

import { Button } from "../../../../../components/ui";

/**
 * Declared error boundary for an unexpected case-load failure (Screen 21,
 * Error). The retry re-renders the segment; the rendered inline failure in the
 * page covers the expected gateway failures.
 */
export default function CaseError({ reset }: { error: Error; reset: () => void }) {
  return (
    <div className="flex flex-col gap-4 rounded-md border border-crimson-300 bg-crimson-100 p-4 text-crimson-900">
      <p role="alert" className="font-body text-label font-medium">
        The case could not be rendered
      </p>
      <p className="font-body text-body">
        Something went wrong while drawing this case. Try again; if it keeps failing, quote the time
        to Support.
      </p>
      <div>
        <Button variant="secondary" onClick={reset}>
          Try again
        </Button>
      </div>
    </div>
  );
}
