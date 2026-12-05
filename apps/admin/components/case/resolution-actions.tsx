"use client";

import { useState } from "react";

import type { ResolutionStatus } from "../../lib/enforcement";

import { Button } from "../ui";
import { ResolutionDialog } from "./resolution-dialog";

export interface ResolutionActionsProps {
  caseId: string;
}

/** Case resolution controls, each opening the reason dialog that guards it. */
export function ResolutionActions({ caseId }: ResolutionActionsProps) {
  const [decision, setDecision] = useState<ResolutionStatus | null>(null);

  return (
    <div className="flex flex-wrap gap-2">
      <Button variant="primary" onClick={() => setDecision("resolved")}>
        Resolve case
      </Button>
      <Button variant="outline" onClick={() => setDecision("dismissed")}>
        Dismiss case
      </Button>
      <ResolutionDialog
        open={decision !== null}
        onClose={() => setDecision(null)}
        caseId={caseId}
        status={decision ?? "resolved"}
      />
    </div>
  );
}
