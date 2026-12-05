"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { resolveCaseAction } from "../../app/actions/cases";
import { normaliseReason, type EnforcementFailureCode, type ResolutionStatus } from "../../lib/enforcement";
import { enforcementFailureCopy } from "../../lib/enforcement-copy";

import { Alert, Button, Dialog, TextAreaField } from "../ui";

export interface ResolutionDialogProps {
  open: boolean;
  onClose: () => void;
  caseId: string;
  status: ResolutionStatus;
}

const TITLES: Readonly<Record<ResolutionStatus, string>> = {
  resolved: "Resolve this case",
  dismissed: "Dismiss this case",
};

const CONFIRM: Readonly<Record<ResolutionStatus, string>> = {
  resolved: "Resolve case",
  dismissed: "Dismiss case",
};

/**
 * Resolution confirmation (Screen 21; FEAT-014).
 *
 * The reason is required: the confirm action stays disabled until the reason has
 * content, and the server action validates it again before the API writes the
 * audit entry and closes the case.
 */
export function ResolutionDialog({ open, onClose, caseId, status }: ResolutionDialogProps) {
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
      const outcome = await resolveCaseAction({ caseId, status, reason });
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
            variant={status === "dismissed" ? "secondary" : "primary"}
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
        <p>
          This closes the case and records an append-only audit entry with your name, role, reason,
          and the time. The decision cannot be edited afterwards.
        </p>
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
          hint="Give the reason another reviewer will read in the audit log."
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
