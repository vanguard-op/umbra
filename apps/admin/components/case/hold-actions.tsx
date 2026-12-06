"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import type { HoldDecisionStatus } from "../../lib/enforcement";
import { Button } from "../ui/button";
import type { DecideHoldAction } from "./actions";
import { HoldDecisionDialog } from "./hold-decision-dialog";

export interface HoldActionsProps {
  caseId: string;
  holdId: string;
  canDecide: boolean;
  held: boolean;
  action: DecideHoldAction;
}

/**
 * Clear or block a held message. The live region stays mounted across the
 * refresh so the result is announced after the server projects the decision.
 */
export function HoldActions({
  caseId,
  holdId,
  canDecide,
  held,
  action,
}: HoldActionsProps) {
  const router = useRouter();
  const [dialog, setDialog] = useState<HoldDecisionStatus | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  function onSuccess(status: HoldDecisionStatus): void {
    setMessage(
      status === "cleared"
        ? "Hold cleared. The message may send once the audit entry is written."
        : "Message blocked. It will not send.",
    );
    setDialog(null);
    router.refresh();
  }

  const live = (
    <p
      role="status"
      aria-live="polite"
      className={
        message === null ? "sr-only" : "text-caption text-text-secondary"
      }
    >
      {message ?? ""}
    </p>
  );

  if (!held || !canDecide) return live;

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => setDialog("cleared")}>
          Clear hold
        </Button>
        <Button variant="outline" onClick={() => setDialog("blocked")}>
          Block message
        </Button>
      </div>
      {live}
      {dialog !== null ? (
        <HoldDecisionDialog
          open
          caseId={caseId}
          holdId={holdId}
          status={dialog}
          action={action}
          onClose={() => setDialog(null)}
          onSuccess={() => onSuccess(dialog)}
        />
      ) : null}
    </div>
  );
}
