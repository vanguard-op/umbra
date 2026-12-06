"use client";

import { useEffect, useState, type FormEvent } from "react";

import {
  REASON_MAX_LENGTH,
  type EnforcementOutcome,
} from "../../lib/enforcement";
import { enforcementFailureCopy } from "../../lib/enforcement-copy";
import { Alert } from "../ui/alert";
import { Button, type ButtonVariant } from "../ui/button";
import { Dialog } from "../ui/dialog";
import { TextAreaField } from "../ui/field";

export interface ReasonDialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description: string;
  confirmLabel: string;
  confirmVariant?: ButtonVariant;
  idPrefix: string;
  submit: (reason: string) => Promise<EnforcementOutcome>;
  onSuccess: () => void;
}

/**
 * The shared reason gate for a privileged write (C-002; FEAT-011, FEAT-014).
 * The confirm action stays disabled until a non-empty reason is present, and
 * the server action re-validates the same rule before any effect.
 */
export function ReasonDialog({
  open,
  onClose,
  title,
  description,
  confirmLabel,
  confirmVariant = "primary",
  idPrefix,
  submit,
  onSuccess,
}: ReasonDialogProps) {
  const [reason, setReason] = useState("");
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const trimmed = reason.trim();
  const canSubmit = trimmed.length > 0 && !pending;

  useEffect(() => {
    if (open) return;
    setReason("");
    setFailure(null);
    setPending(false);
  }, [open]);

  async function onSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSubmit) return;
    setPending(true);
    setFailure(null);
    let outcome: EnforcementOutcome;
    try {
      outcome = await submit(trimmed);
    } catch {
      outcome = { ok: false, code: "failed" };
    }
    setPending(false);
    if (!outcome.ok) {
      setFailure(enforcementFailureCopy(outcome.code));
      return;
    }
    setReason("");
    onSuccess();
  }

  return (
    <Dialog open={open} onClose={onClose} title={title} description={description}>
      <form onSubmit={(event) => void onSubmit(event)} className="flex flex-col gap-4">
        <TextAreaField
          id={`${idPrefix}-reason`}
          label="Reason"
          hint="Stored in the audit log with your name, role, and the time."
          value={reason}
          maxLength={REASON_MAX_LENGTH}
          disabled={pending}
          onChange={(event) => setReason(event.target.value)}
        />
        <p className="font-mono text-caption text-text-secondary">
          {reason.length}/{REASON_MAX_LENGTH}
        </p>

        {failure !== null ? (
          <Alert tone="danger" title="Decision not applied" live="assertive">
            {failure}
          </Alert>
        ) : null}

        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="ghost" type="button" onClick={onClose} disabled={pending}>
            Cancel
          </Button>
          <Button variant={confirmVariant} type="submit" disabled={!canSubmit}>
            {pending ? "Applying…" : confirmLabel}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
