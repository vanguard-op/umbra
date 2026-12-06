import type { ApiFailureCode } from "../../lib/server/admin-api";
import { Alert } from "../ui/alert";
import { ButtonLink } from "../ui/button";

function auditErrorCopy(code: ApiFailureCode): string {
  switch (code) {
    case "forbidden":
      return "Your staff role cannot read the audit log.";
    case "rate_limited":
      return "Too many requests. Wait a moment, then try again.";
    case "network":
      return "The console could not reach the audit service. Check your connection.";
    case "unavailable":
      return "The audit store is unavailable right now. No entries changed.";
    case "unauthenticated":
      return "Your session ended. Sign in again to continue.";
    default:
      return "The audit log could not be loaded. No entries changed.";
  }
}

export interface AuditErrorProps {
  code: ApiFailureCode;
  retryHref: string;
}

/** Screen 22 error: inline, with a retry that keeps the current filters. */
export function AuditError({ code, retryHref }: AuditErrorProps) {
  return (
    <Alert
      tone="danger"
      title="Audit log unavailable"
      live="assertive"
      className="mt-5"
      action={
        <ButtonLink variant="outline" href={retryHref}>
          Try again
        </ButtonLink>
      }
    >
      {auditErrorCopy(code)}
    </Alert>
  );
}
