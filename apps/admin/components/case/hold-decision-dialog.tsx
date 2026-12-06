"use client";

import type { HoldDecisionStatus } from "../../lib/enforcement";
import type { DecideHoldAction } from "./actions";
import { ReasonDialog } from "./reason-dialog";

export interface HoldDecisionDialogProps {
  open: boolean;
  caseId: string;
  holdId: string;
  status: HoldDecisionStatus;
  action: DecideHoldAction;
  onClose: () => void;
  onSuccess: () => void;
}

/** Clear or block a held message with a reason (Screen 21; FEAT-011). */
export function HoldDecisionDialog({
  open,
  caseId,
  holdId,
  status,
  action,
  onClose,
  onSuccess,
}: HoldDecisionDialogProps) {
  const clearing = status === "cleared";
  return (
    <ReasonDialog
      open={open}
      onClose={onClose}
      title={clearing ? "Clear hold" : "Block message"}
      description={
        clearing
          ? "The message may send once the audit entry is written. The hold records you and the clearance time."
          : "The message will not send. The hold records you, the decision time, and your reason."
      }
      confirmLabel={clearing ? "Clear hold" : "Block message"}
      confirmVariant={clearing ? "secondary" : "outline"}
      idPrefix={`hold-${status}`}
      submit={(reason) => action({ caseId, holdId, status, reason })}
      onSuccess={onSuccess}
    />
  );
}
