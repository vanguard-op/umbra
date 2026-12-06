import type { ApiFailureCode } from "../../lib/server/admin-api";
import { Alert } from "../ui/alert";
import { ButtonLink } from "../ui/button";

function queueErrorCopy(code: ApiFailureCode): string {
  switch (code) {
    case "forbidden":
      return "Your staff role cannot read this queue.";
    case "rate_limited":
      return "Too many requests. Wait a moment, then try again.";
    case "network":
      return "The console could not reach the case service. Check your connection.";
    case "unavailable":
      return "The case service is unavailable right now. Nothing on this page changed.";
    case "unauthenticated":
      return "Your session ended. Sign in again to continue.";
    default:
      return "The case queue could not be loaded. Nothing on this page changed.";
  }
}

export interface QueueErrorProps {
  code: ApiFailureCode;
  retryHref: string;
}

/** Screen 20 error state: inline, with a retry that keeps the current filters. */
export function QueueError({ code, retryHref }: QueueErrorProps) {
  return (
    <Alert
      tone="danger"
      title="Queue unavailable"
      live="assertive"
      className="mt-5"
      action={
        <ButtonLink variant="outline" href={retryHref}>
          Try again
        </ButtonLink>
      }
    >
      {queueErrorCopy(code)}
    </Alert>
  );
}
