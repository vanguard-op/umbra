"use client";

import { Alert } from "../../../../components/ui/alert";
import { Button, ButtonLink } from "../../../../components/ui/button";

/** Screen 22 unexpected failure: inline, with retry and a way back. */
export default function AuditLogError({
  reset,
}: Readonly<{ error: Error; reset: () => void }>) {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <Alert
        tone="danger"
        title="Audit log unavailable"
        live="assertive"
        action={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={reset}>
              Try again
            </Button>
            <ButtonLink variant="ghost" href="/admin">
              Back to cases
            </ButtonLink>
          </div>
        }
      >
        The audit log could not be shown. No entries changed. Try again or return to
        the case queue.
      </Alert>
    </div>
  );
}
