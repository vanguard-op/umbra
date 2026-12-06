"use client";

import { Alert } from "../../../components/ui/alert";
import { Button, ButtonLink } from "../../../components/ui/button";

/** Unexpected queue failure: inline, with a retry and a safe way back. */
export default function ConsoleError({ reset }: Readonly<{ error: Error; reset: () => void }>) {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <Alert
        tone="danger"
        title="Console error"
        live="assertive"
        action={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" type="button" onClick={reset}>
              Try again
            </Button>
            <ButtonLink variant="ghost" href="/admin">
              Back to cases
            </ButtonLink>
          </div>
        }
      >
        This page could not be shown. Nothing was changed. Reload to try again.
      </Alert>
    </div>
  );
}
