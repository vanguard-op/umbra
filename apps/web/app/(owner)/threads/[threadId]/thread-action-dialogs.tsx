"use client";

/**
 * The three contact dialogs Screen 8 declares: Report, Block confirmation, and Withdraw consent
 * (FEAT-009, FEAT-010; C-001). The thread menu and the shadow profile both open them, so one leaf
 * owns their fields, typed failure mapping, and telemetry rather than each surface restating them.
 *
 * A confirmed write is announced and the route refreshed by the caller; nothing changes on screen
 * until the gateway accepts it. EVT-022 and EVT-023 fire only after success.
 */
import { useId, useEffect, useState } from "react";

import {
  Alert,
  Button,
  Dialog,
  Field,
  Select,
  TextArea,
} from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import { useOnline } from "../../friends/use-online";
import {
  blockThreadPerson,
  submitThreadReport,
  withdrawThreadConsent,
} from "./actions";
import { fill, threadCopy } from "./thread-copy";
import { failureMessage, reportCategoryLabel } from "./thread-format";
import { isReportCategory, type UserReportCategory } from "./thread-types";

export type ThreadActionDialog = "report" | "block" | "withdraw";

const REPORT_CATEGORIES: readonly UserReportCategory[] = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
];

export interface ThreadActionDialogsProps {
  readonly threadId: string;
  /** The friendship behind a shadow-to-shadow thread, absent on an owner-shadow thread. */
  readonly friendshipId: string | null;
  /** The other person's account; blocking cannot apply without one. */
  readonly counterpartUserId: string | null;
  readonly counterpartName: string;
  readonly open: ThreadActionDialog | null;
  readonly onClose: () => void;
  /** Runs after the gateway confirms the write, so the caller can announce and revalidate. */
  readonly onCompleted: (dialog: ThreadActionDialog, message: string) => void;
}

/** Screen 8 → Report dialog, Block confirmation, and Withdraw consent dialog. */
export function ThreadActionDialogs({
  threadId,
  friendshipId,
  counterpartUserId,
  counterpartName,
  open,
  onClose,
  onCompleted,
}: ThreadActionDialogsProps) {
  const telemetry = useTelemetry();
  const online = useOnline();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reportCategory, setReportCategory] = useState<UserReportCategory>("harassment");
  const [reportDetail, setReportDetail] = useState("");
  const [reportError, setReportError] = useState<string | null>(null);
  const formId = useId();

  // Each dialog starts on a clean failure state; a report draft stays as the owner typed it.
  useEffect(() => {
    setError(null);
    setReportError(null);
  }, [open]);

  async function confirmWithdraw() {
    if (friendshipId === null) return;
    setBusy(true);
    setError(null);
    const result = await withdrawThreadConsent({ threadId, friendshipId });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    telemetry.dispatch("consent_withdrawn", { shadowConsent: "none" });
    onCompleted("withdraw", threadCopy.withdraw.confirmed);
  }

  async function confirmBlock() {
    if (counterpartUserId === null) return;
    setBusy(true);
    setError(null);
    const result = await blockThreadPerson({ threadId, blockedUserId: counterpartUserId });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    onCompleted(
      "block",
      fill(threadCopy.block.blockedTitle, { name: counterpartName }),
    );
  }

  async function submitReport() {
    const detail = reportDetail.trim();
    if (detail.length === 0 || detail.length > 2000) {
      setReportError(threadCopy.report.validation);
      return;
    }
    setBusy(true);
    setReportError(null);
    const result = await submitThreadReport({
      threadId,
      category: reportCategory,
      detail,
    });
    setBusy(false);
    if (!result.ok) {
      setReportError(failureMessage(result.failure));
      return;
    }
    telemetry.dispatch("report_submitted", { category: reportCategory });
    setReportDetail("");
    onCompleted("report", threadCopy.report.submitted);
  }

  return (
    <>
      <Dialog
        open={open === "withdraw"}
        onClose={onClose}
        title={threadCopy.withdraw.title}
        description={threadCopy.withdraw.body}
        dismissLabel={threadCopy.withdraw.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={onClose} disabled={busy}>
              {threadCopy.withdraw.cancel}
            </Button>
            <Button variant="destructive" onClick={() => void confirmWithdraw()} isPending={busy}>
              {threadCopy.withdraw.confirm}
            </Button>
          </>
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}
      </Dialog>

      <Dialog
        open={open === "block"}
        onClose={onClose}
        title={fill(threadCopy.block.title, { name: counterpartName })}
        description={threadCopy.block.body}
        dismissLabel={threadCopy.block.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={onClose} disabled={busy}>
              {threadCopy.block.cancel}
            </Button>
            <Button variant="destructive" onClick={() => void confirmBlock()} isPending={busy}>
              {threadCopy.block.confirm}
            </Button>
          </>
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}
      </Dialog>

      <Dialog
        open={open === "report"}
        onClose={onClose}
        title={threadCopy.report.title}
        description={threadCopy.report.intro}
        dismissLabel={threadCopy.report.close}
        footer={
          <>
            <Button variant="ghost" onClick={onClose} disabled={busy}>
              {threadCopy.report.cancel}
            </Button>
            <Button form={formId} type="submit" isPending={busy} disabled={!online}>
              {threadCopy.report.submit}
            </Button>
          </>
        }
      >
        <form
          noValidate
          id={formId}
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            void submitReport();
          }}
        >
          <Field id={`${formId}-category`} label={threadCopy.report.category}>
            {(control) => (
              <Select
                {...control}
                value={reportCategory}
                onChange={(event) => {
                  if (isReportCategory(event.target.value)) {
                    setReportCategory(event.target.value);
                  }
                }}
              >
                {REPORT_CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {reportCategoryLabel(category)}
                  </option>
                ))}
              </Select>
            )}
          </Field>

          <Field
            id={`${formId}-detail`}
            label={threadCopy.report.detail}
            hint={threadCopy.report.detailHint}
            {...(reportError === null ? {} : { error: reportError })}
          >
            {(control) => (
              <TextArea
                {...control}
                value={reportDetail}
                onChange={(event) => setReportDetail(event.target.value)}
                placeholder={threadCopy.report.detailPlaceholder}
                maxLength={2000}
              />
            )}
          </Field>

          {online ? null : (
            <p role="status" className="text-caption text-text-secondary">
              {threadCopy.header.connectToChange}
            </p>
          )}
        </form>
      </Dialog>
    </>
  );
}
