"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { formatUtc, reportStatusLabel } from "../../lib/format";
import type { ReportStatus } from "../../lib/server/admin-api";
import type { ResolutionStatus } from "../../lib/enforcement";
import { reportStatusTone } from "../signals";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Section } from "../ui/card";
import type { ResolveCaseAction } from "./actions";
import { ResolutionDialog } from "./resolution-dialog";

export interface EnforcementPanelProps {
  caseId: string;
  status: ReportStatus;
  resolvedAt: string | null;
  canResolve: boolean;
  action: ResolveCaseAction;
}

/**
 * The case decision controls. A Support view renders no control at all; the
 * shell states the role boundary once instead of showing a disabled button.
 */
export function EnforcementPanel({
  caseId,
  status,
  resolvedAt,
  canResolve,
  action,
}: EnforcementPanelProps) {
  const router = useRouter();
  const [dialog, setDialog] = useState<ResolutionStatus | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const isOpen = status === "open" || status === "triaged";
  const live = (
    <p
      role="status"
      aria-live="polite"
      className={message === null ? "sr-only" : "text-caption text-text-secondary"}
    >
      {message ?? ""}
    </p>
  );

  function onSuccess(resolution: ResolutionStatus): void {
    setMessage(
      resolution === "resolved"
        ? "Case resolved. The audit entry is written."
        : "Case dismissed. The audit entry is written.",
    );
    setDialog(null);
    router.refresh();
  }

  if (!isOpen) {
    return (
      <Section title="Decision">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={reportStatusTone(status)} dot>
            {reportStatusLabel(status)}
          </Badge>
          {resolvedAt !== null ? (
            <span className="font-mono text-caption text-text-secondary">
              {formatUtc(resolvedAt)}
            </span>
          ) : null}
        </div>
        <p className="mt-2 text-caption text-text-secondary">
          This case is closed. The context is read-only.
        </p>
        {live}
      </Section>
    );
  }

  if (!canResolve) return null;

  return (
    <Section title="Decision">
      <p className="text-body text-text-secondary">
        Close the case with a reason. The decision is audited before it takes effect.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => setDialog("resolved")}>
          Resolve case
        </Button>
        <Button variant="outline" onClick={() => setDialog("dismissed")}>
          Dismiss case
        </Button>
      </div>
      {live}
      {dialog !== null ? (
        <ResolutionDialog
          open
          caseId={caseId}
          status={dialog}
          action={action}
          onClose={() => setDialog(null)}
          onSuccess={() => onSuccess(dialog)}
        />
      ) : null}
    </Section>
  );
}
