"use client";

import type { ResolutionStatus } from "../../lib/enforcement";
import type { ResolveCaseAction } from "./actions";
import { ReasonDialog } from "./reason-dialog";

export interface ResolutionDialogProps {
  open: boolean;
  caseId: string;
  status: ResolutionStatus;
  action: ResolveCaseAction;
  onClose: () => void;
  onSuccess: () => void;
}

/** Resolve or dismiss the case with a reason (Screen 21; FEAT-014). */
export function ResolutionDialog({
  open,
  caseId,
  status,
  action,
  onClose,
  onSuccess,
}: ResolutionDialogProps) {
  const resolving = status === "resolved";
  return (
    <ReasonDialog
      open={open}
      onClose={onClose}
      title={resolving ? "Resolve case" : "Dismiss case"}
      description={
        resolving
          ? "This closes the case. The audit entry records your name, role, reason, and the time."
          : "This closes the case as dismissed. The audit entry records your name, role, reason, and the time."
      }
      confirmLabel={resolving ? "Resolve case" : "Dismiss case"}
      confirmVariant={resolving ? "secondary" : "outline"}
      idPrefix={`resolution-${status}`}
      submit={(reason) => action({ caseId, status, reason })}
      onSuccess={onSuccess}
    />
  );
}
