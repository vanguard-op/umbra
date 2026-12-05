import type { EnforcementFailureCode } from "./enforcement";

/** Screen copy for a refused or failed privileged write (Screen 21). */
export function enforcementFailureCopy(code: EnforcementFailureCode): string {
  switch (code) {
    case "reason_required":
      return "Enter a reason before confirming.";
    case "reason_too_long":
      return "Keep the reason to 500 characters or fewer.";
    case "forbidden":
      return "Your staff role cannot make this decision.";
    case "conflict":
      return "Another reviewer already decided this. Reload to see their decision.";
    case "not_found":
      return "This case or hold is no longer available.";
    case "unavailable":
      return "The audit store is unavailable, so nothing was applied. Try again.";
    case "network":
      return "The console could not reach the server. Nothing was applied.";
    case "failed":
      return "The decision was not applied. Try again.";
  }
}
