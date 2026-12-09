"use client";

/**
 * Retry control for a failed digest (Screen 27 → Failed, FEAT-012).
 *
 * The write waits for a connection, disables while in flight, and maps the contract's typed
 * failures to the screen's own copy. A 409 means the latest digest is no longer failed.
 */
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, Button } from "../../../components/primitives";
import type { ApiFailureCode } from "../../../lib/api/failures";

import type { DigestRetryResult } from "./actions";
import { digestCopy } from "./copy";
import { useOnline } from "../home/notices";

function failureMessage(code: ApiFailureCode): string {
  switch (code) {
    case "unauthenticated":
      return digestCopy.failed.sessionEnded;
    case "conflict":
      return digestCopy.failed.conflict;
    case "forbidden":
      return digestCopy.failed.forbidden;
    case "rate_limited":
      return digestCopy.failed.rateLimited;
    case "network":
      return digestCopy.failed.offline;
    default:
      return digestCopy.failed.retryError;
  }
}

export function RetryDigest({
  onRetry,
}: {
  readonly onRetry: () => Promise<DigestRetryResult>;
}) {
  const router = useRouter();
  const online = useOnline();
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function retry(): Promise<void> {
    if (!online || pending) return;
    setPending(true);
    setFailure(null);
    const result = await onRetry();
    setPending(false);
    if (result.ok) {
      router.refresh();
      return;
    }
    setFailure(failureMessage(result.code));
  }

  return (
    <div className="flex flex-col gap-2">
      <div>
        <Button
          variant="outline"
          isPending={pending}
          disabled={!online}
          onClick={() => {
            void retry();
          }}
        >
          {pending ? digestCopy.failed.pending : digestCopy.failed.retry}
        </Button>
      </div>
      {online ? null : (
        <p className="text-caption text-text-secondary">{digestCopy.failed.offline}</p>
      )}
      {failure === null ? null : (
        <Alert tone="error" title={failure}>
          {digestCopy.failed.body}
        </Alert>
      )}
    </div>
  );
}
