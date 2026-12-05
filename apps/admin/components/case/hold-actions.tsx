"use client";

import { useState } from "react";

import type { HoldDecisionStatus } from "../../lib/enforcement";

import { Button } from "../ui";
import { HoldDecisionDialog } from "./hold-decision-dialog";

export interface HoldActionsProps {
  caseId: string;
  holdId: string;
}

/** The two hold decisions, each opening the reason dialog that guards it. */
export function HoldActions({ caseId, holdId }: HoldActionsProps) {
  const [decision, setDecision] = useState<HoldDecisionStatus | null>(null);

  return (
    <div className="flex flex-wrap gap-2">
      <Button variant="primary" onClick={() => setDecision("cleared")}>
        Clear hold
      </Button>
      <Button variant="outline" onClick={() => setDecision("blocked")}>
        Block message
      </Button>
      <HoldDecisionDialog
        open={decision !== null}
        onClose={() => setDecision(null)}
        caseId={caseId}
        holdId={holdId}
        status={decision ?? "cleared"}
      />
    </div>
  );
}
