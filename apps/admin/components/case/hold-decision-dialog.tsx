"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { decideHoldAction } from "../../app/actions/cases";
import {
  normaliseReason,
  type EnforcementFailureCode,
  type HoldDecisionStatus,
} from "../../lib/enforcement";
import { enforcementFailureCopy } from "../../lib/enforcement-copy";

import { Alert, Button, Dialog, TextAreaField } from "../ui";

export interface HoldDecisionDialogProps {
  open: boolean;
  onClose: () => void;
  caseId: string;
  holdId: string;
  status: HoldDecisionStatus;
}

const TITLES: Readonly<Record<HoldDecisionStatus, string>> = {
  cleared: "Clear this safety hold",
  blocked: "Block this message",
};

const CONFIRM: Readonly<Record<HoldDecisionStatus, string>> = {
  cleared: "Clear hold",
  blocked: "Block message",
};

const EXPLANATION: Readonly<Record<HoldDecisionStatus, string>> = {
  cleared:
    "Clearing releases the held message so it may send. The hold records your name and the time, and the audit entry is written before the message can send.",
  blocked:
    "Blocking keeps the message from ever sending. The hold records your name and the time, and the audit entry is written with your reason.",
};

/**
 * Hold decision confirmation (Screen 21; FEAT-011, FEAT-014).
 *
 * The reason is required: confirm stays disabled until it has content, and the
 * server action validates it again before the API writes the audit entry and
 * decides the hold. A hold is decided once, by its identifier.
 */
export function HoldDecisionDialog({
  open,
  onClose,
  caseId,
  holdId,
  status,
}: HoldDecisionDialogProps) {
  const router = useRouter();
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [failure, setFailure] = useState<EnforcementFailureCode | null>(null);

  useEffect(() => {
    if (open) {
      setReason("");
      setFailure(null);
      setSubmitting(false);
    }
  }, [open, status]);

  const ready = normaliseReason(reason) !== null;

  const confirm = async () => {
    if (!ready || submitting) return;
    setSubmitting(true);
    setFailure(null);
    try {
      const outcome = await decideHoldAction({ caseId, holdId, status, reason });
      if (outcome.ok) {
        onClose();
        router.refresh();
      } else {
        setFailure(outcome.code);
      }
    } catch {
      setFailure("network");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={TITLES[status]}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button
            variant={status === "blocked" ? "destructive" : "primary"}
            onClick={() => {
              void confirm();
            }}
            disabled={!ready}
            loading={submitting}
          >
            {CONFIRM[status]}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-4">
        <p>{EXPLANATION[status]}</p>
        <p className="font-mono text-caption text-text-secondary">Hold {holdId}</p>
        <TextAreaField
          label="Reason"
          value={reason}
          onChange={(event) => {
            setReason(event.target.value);
            setFailure(null);
          }}
          required
          maxLength={500}
          disabled={submitting}
          hint="The reason is visible to other staff in the audit log."
          autoFocus
        />
        {ready ? null : (
          <p className="font-body text-caption text-text-secondary">
            A reason is required before you can confirm.
          </p>
        )}
        {failure === null ? null : (
          <Alert tone="danger" title="Decision not applied">
            {enforcementFailureCopy(failure)}
          </Alert>
        )}
      </div>
    </Dialog>
  );
}
