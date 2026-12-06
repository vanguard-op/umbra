import type { ApiFailureCode } from "../../lib/server/admin-api";
import { Alert } from "../ui/alert";
import { ButtonLink } from "../ui/button";
import { EmptyState } from "../ui/empty-state";

/** Screen 21 not-found: the same notice for absent and out-of-scope cases. */
export function CaseMissing({ backHref = "/admin" }: Readonly<{ backHref?: string }>) {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <EmptyState
        title="Case not available"
        description="This case is not available to your role, or it no longer exists. Return to the queue to continue."
        action={
          <ButtonLink variant="outline" href={backHref}>
            Back to cases
          </ButtonLink>
        }
      />
    </div>
  );
}

function failureCopy(code: ApiFailureCode): string {
  switch (code) {
    case "network":
      return "The console could not reach the case service. Check your connection.";
    case "unavailable":
      return "The case service is unavailable right now. Nothing on this page changed.";
    case "rate_limited":
      return "Too many requests. Wait a moment, then try again.";
    default:
      return "This case could not be loaded. Nothing on this page changed.";
  }
}

export interface CaseFailureProps {
  code: ApiFailureCode;
  retryHref: string;
  backHref?: string;
}

/** Screen 21 error: inline, with retry, keeping the reviewer on the same case. */
export function CaseFailure({
  code,
  retryHref,
  backHref = "/admin",
}: CaseFailureProps) {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <Alert
        tone="danger"
        title="Case unavailable"
        live="assertive"
        action={
          <div className="flex flex-wrap gap-2">
            <ButtonLink variant="outline" href={retryHref}>
              Try again
            </ButtonLink>
            <ButtonLink variant="ghost" href={backHref}>
              Back to cases
            </ButtonLink>
          </div>
        }
      >
        {failureCopy(code)}
      </Alert>
    </div>
  );
}
