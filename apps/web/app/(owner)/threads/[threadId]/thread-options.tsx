"use client";

/**
 * Thread menu and its three dialogs (Screen 8 → Report, Withdraw consent, Takeover).
 *
 * Each write is disabled offline with the reason shown in the menu, and each result is announced
 * politely after the server confirms it. EVT-012, EVT-022, and EVT-023 fire only after success.
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState, useTransition } from "react";

import {
  Alert,
  Button,
  Dialog,
  Field,
  IconButton,
  Select,
  TextArea,
  buttonClassName,
} from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";
import { useTelemetry } from "../../../../lib/telemetry";
import {
  canPauseThread,
  canResumeThread,
  type PauseCause,
} from "../../../../lib/threads/pause";

import {
  blockThreadPerson,
  setThreadPaused,
  submitThreadReport,
  takeOverThread,
  unblockThreadPerson,
  withdrawThreadConsent,
} from "./actions";
import { useOnline } from "../../friends/use-online";
import { fill, threadCopy } from "./thread-copy";
import { failureMessage, reportCategoryLabel } from "./thread-format";
import {
  isReportCategory,
  type Block,
  type ThreadStatus,
  type UserReportCategory,
} from "./thread-types";

type DialogKind = "report" | "withdraw" | "takeover" | "block" | null;

const TRIGGER_ID = "thread-options-trigger";

const REPORT_CATEGORIES: readonly UserReportCategory[] = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
];

export interface ThreadOptionsProps {
  readonly threadId: string;
  readonly status: ThreadStatus;
  readonly pauseCauses: readonly PauseCause[];
  readonly pausedByUserId: string | null;
  readonly currentUserId: string;
  /** Consent ended makes the thread read-only, so no pause or resume control is offered. */
  readonly consentEnded?: boolean;
  readonly friendshipId: string | null;
  readonly isOwnerShadow: boolean;
  /** The other person's account, absent on an owner-shadow thread where blocking cannot apply. */
  readonly counterpartUserId?: string | null;
  readonly counterpartName?: string;
  /** The viewer's block of the other person, if one exists. */
  readonly block?: Block | null;
  /** The other person blocked the viewer: no block or consent controls are offered. */
  readonly contactUnavailable?: boolean;
  /** The friendship was revoked: the menu offers Report only (Screen 8 → Ended). */
  readonly ended?: boolean;
}

export function ThreadOptions({
  threadId,
  status,
  pauseCauses,
  pausedByUserId,
  currentUserId,
  consentEnded = false,
  friendshipId,
  isOwnerShadow,
  counterpartUserId = null,
  counterpartName = threadCopy.header.unknownFriend,
  block = null,
  contactUnavailable = false,
  ended = false,
}: ThreadOptionsProps) {
  const router = useRouter();
  const telemetry = useTelemetry();
  const online = useOnline();
  const [open, setOpen] = useState(false);
  const [dialog, setDialog] = useState<DialogKind>(null);
  const [pending, startTransition] = useTransition();
  const [busy, setBusy] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [reportCategory, setReportCategory] = useState<UserReportCategory>("harassment");
  const [reportDetail, setReportDetail] = useState("");
  const [reportError, setReportError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const formId = useId();

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (containerRef.current !== null && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  function refresh() {
    startTransition(() => {
      router.refresh();
    });
  }

  function closeMenu() {
    setOpen(false);
  }

  /** Native dialogs restore focus to the opener; the menu item unmounts, so the trigger takes it. */
  function closeDialog() {
    setDialog(null);
    window.setTimeout(() => {
      document.getElementById(TRIGGER_ID)?.focus();
    }, 0);
  }

  async function changePause(paused: boolean) {
    setBusy(true);
    setError(null);
    const result = await setThreadPaused({ threadId, paused });
    setBusy(false);
    if (!result.ok) {
      // The thread stays as it was; no refresh applies a state the server never accepted.
      setError(failureMessage(result.failure));
      return;
    }
    setAnnouncement(
      paused ? threadCopy.header.pauseStarted : threadCopy.header.resumeStarted,
    );
    closeMenu();
    refresh();
  }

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
    setAnnouncement(threadCopy.withdraw.confirmed);
    closeDialog();
    refresh();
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
    setAnnouncement(fill(threadCopy.block.blockedTitle, { name: counterpartName }));
    closeDialog();
    refresh();
  }

  async function unblockPerson() {
    if (block === null) return;
    setBusy(true);
    setError(null);
    const result = await unblockThreadPerson({ threadId, blockId: block.id });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    setAnnouncement(fill(threadCopy.block.unblocked, { name: counterpartName }));
    refresh();
  }

  async function confirmTakeover() {
    setBusy(true);
    setError(null);
    const result = await takeOverThread({ threadId });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    telemetry.dispatch("takeover_started", { kind: "shadow_shadow" });
    setAnnouncement(threadCopy.takeover.started);
    closeDialog();
    refresh();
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
    setAnnouncement(threadCopy.report.submitted);
    setReportDetail("");
    closeDialog();
    refresh();
  }

  const offlineReason = online ? null : threadCopy.header.connectToChange;
  // A revoked friendship or a block on either side makes the thread read-only: no pause,
  // takeover, or consent changes.
  const locked = ended || contactUnavailable || block !== null;
  // Only an active thread accepts a pause, and only the pausing owner resumes it while no safety
  // or provider cause also holds it (Screen 8; FEAT-004).
  const pauseSettingAllowed = !isOwnerShadow && !locked && !consentEnded;
  const pauseAvailable =
    pauseSettingAllowed &&
    canPauseThread({ status, pauseCauses, pausedByUserId });
  const resumeAvailable =
    pauseSettingAllowed && canResumeThread({ status, pauseCauses, pausedByUserId }, currentUserId);
  const blockLabel = fill(
    block === null ? threadCopy.block.blockMenu : threadCopy.block.unblockMenu,
    { name: counterpartName },
  );

  return (
    <div ref={containerRef} className="relative flex flex-col items-end gap-2">
      <IconButton
        id={TRIGGER_ID}
        icon="menu"
        label={open ? threadCopy.header.closeOptions : threadCopy.header.options}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      />

      {open ? (
        <div
          role="menu"
          aria-label={threadCopy.header.options}
          className="absolute top-full right-0 z-10 mt-2 flex w-64 flex-col gap-1 rounded-md border border-border bg-surface p-2 shadow-2"
        >
          {pauseAvailable ? (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => void changePause(true)}
            >
              {threadCopy.header.pause}
            </Button>
          ) : resumeAvailable ? (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => void changePause(false)}
            >
              {threadCopy.header.resume}
            </Button>
          ) : null}

          {isOwnerShadow || locked ? null : (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => {
                setError(null);
                setDialog("takeover");
                closeMenu();
              }}
            >
              {threadCopy.header.takeOver}
            </Button>
          )}

          {ended || counterpartUserId === null || contactUnavailable ? null : block === null ? (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => {
                setError(null);
                setDialog("block");
                closeMenu();
              }}
            >
              {blockLabel}
            </Button>
          ) : (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => {
                closeMenu();
                void unblockPerson();
              }}
            >
              {blockLabel}
            </Button>
          )}

          {isOwnerShadow ? null : (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => {
                setReportError(null);
                setDialog("report");
                closeMenu();
              }}
            >
              {threadCopy.header.report}
            </Button>
          )}

          {isOwnerShadow || locked ? null : friendshipId === null ? (
            <Link
              role="menuitem"
              href="/friends"
              className={cx(buttonClassName("ghost"), "w-full justify-start")}
            >
              {threadCopy.withdraw.manageInFriends}
            </Link>
          ) : (
            <Button
              role="menuitem"
              variant="ghost"
              className="w-full justify-start"
              disabled={!online || busy}
              onClick={() => {
                setError(null);
                setDialog("withdraw");
                closeMenu();
              }}
            >
              {threadCopy.header.withdraw}
            </Button>
          )}

          {ended ? null : (
            <Link
              role="menuitem"
              href="/activity"
              className={cx(buttonClassName("ghost"), "w-full justify-start")}
            >
              {threadCopy.header.actionLog}
            </Link>
          )}

          {offlineReason === null ? null : (
            <p className="px-2 pt-2 text-caption text-text-secondary">{offlineReason}</p>
          )}
        </div>
      ) : null}

      {announcement.length > 0 ? (
        <p role="status" aria-live="polite" className="text-caption text-sage-700">
          {announcement}
        </p>
      ) : null}
      {error === null ? null : (
        <p role="alert" className="max-w-64 text-caption text-crimson-500">
          {error}
        </p>
      )}

      <Dialog
        open={dialog === "withdraw"}
        onClose={closeDialog}
        title={threadCopy.withdraw.title}
        description={threadCopy.withdraw.body}
        dismissLabel={threadCopy.withdraw.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={closeDialog} disabled={busy}>
              {threadCopy.withdraw.cancel}
            </Button>
            <Button variant="destructive" onClick={confirmWithdraw} isPending={busy}>
              {threadCopy.withdraw.confirm}
            </Button>
          </>
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}
      </Dialog>

      <Dialog
        open={dialog === "takeover"}
        onClose={closeDialog}
        title={threadCopy.takeover.title}
        description={threadCopy.takeover.body}
        dismissLabel={threadCopy.takeover.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={closeDialog} disabled={busy}>
              {threadCopy.takeover.cancel}
            </Button>
            <Button onClick={confirmTakeover} isPending={busy}>
              {threadCopy.takeover.confirm}
            </Button>
          </>
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}
      </Dialog>

      <Dialog
        open={dialog === "block"}
        onClose={closeDialog}
        title={fill(threadCopy.block.title, { name: counterpartName })}
        description={threadCopy.block.body}
        dismissLabel={threadCopy.block.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={closeDialog} disabled={busy}>
              {threadCopy.block.cancel}
            </Button>
            <Button variant="destructive" onClick={confirmBlock} isPending={busy}>
              {threadCopy.block.confirm}
            </Button>
          </>
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}
      </Dialog>

      <Dialog
        open={dialog === "report"}
        onClose={closeDialog}
        title={threadCopy.report.title}
        description={threadCopy.report.intro}
        dismissLabel={threadCopy.report.close}
        footer={
          <>
            <Button variant="ghost" onClick={closeDialog} disabled={busy}>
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
    </div>
  );
}
