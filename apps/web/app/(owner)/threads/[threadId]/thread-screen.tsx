"use client";

/**
 * Screen 8: Thread (FEAT-004, FEAT-007, FEAT-009, FEAT-010, FEAT-011; C-001).
 *
 * The disclosure banner, message list, approval sheet, composer, and the report, withdraw, and
 * takeover dialogs share one client leaf because they share the thread's live state. The page above
 * this leaf is a Server Component: it resolves the session, reads C-001, and passes data only.
 *
 * Declared states composed here: loading (route skeleton), empty, error (page), offline, paused,
 * held, blocked, self-harm crisis, crisis unavailable, approval ready, approval editing, approval
 * edited, approval expired, report default/submitted, withdraw confirmed, takeover open, and
 * read-only.
 */
import Link from "next/link";
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";

import { Alert, Badge, Button, TextAreaField } from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import {
  decideThreadApproval,
  sendThreadMessage,
  setThreadPaused,
  submitThreadReport,
  takeOverThread,
  withdrawThreadConsent,
} from "./actions";
import { ApprovalSheet } from "./thread-approval";
import { threadCopy, fill } from "./thread-copy";
import { ReportDialog, TakeoverDialog, WithdrawDialog, type ReportStage } from "./thread-dialogs";
import {
  chronological,
  conversationHeader,
  displayNameForUser,
  failureMessage,
  isApprovalExpired,
  reportCategoryForHold,
} from "./thread-format";
import { MessageList } from "./thread-message-list";
import type {
  ActionResult,
  ApprovalActionEdits,
  ApprovalDecision,
  HeldMessage,
  Message,
  SafeFailure,
  ThreadScreenProps,
  ThreadStatus,
  UserReportCategory,
} from "./thread-types";
import { deliveryStatus, isOwnMessage } from "./thread-types";

const NO_HOLDS: readonly HeldMessage[] = [];

function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `thread-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

/** Tracks the browser connection; the server render starts optimistic and settles after mount. */
function useOnlineStatus(): boolean {
  const [online, setOnline] = useState(true);

  useEffect(() => {
    if (typeof navigator !== "undefined") setOnline(navigator.onLine);
    const handleOnline = () => setOnline(true);
    const handleOffline = () => setOnline(false);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  return online;
}

function failureFromThrown(): SafeFailure {
  return { code: "network", status: 0 };
}

function retryHref(threadId: string): string {
  return `/welcome?next=${encodeURIComponent(`/threads/${threadId}`)}`;
}

export function ThreadScreen({
  thread,
  messages: serverMessages,
  approval,
  friendship,
  currentUserId,
  locale,
  timeZone,
  initialNow,
  heldMessages = NO_HOLDS,
}: ThreadScreenProps) {
  const telemetry = useTelemetry();
  const online = useOnlineStatus();

  const [messages, setMessages] = useState<Message[]>(serverMessages);
  const [status, setStatus] = useState<ThreadStatus>(thread.thread.status);
  const [consentEnded, setConsentEnded] = useState(friendship?.shadowConsent === "none");
  const [takenOver, setTakenOver] = useState(false);
  const [nowMs, setNowMs] = useState(() => {
    const parsed = Date.parse(initialNow);
    return Number.isFinite(parsed) ? parsed : Date.now();
  });

  const [draft, setDraft] = useState("");
  const [draftError, setDraftError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [pendingIds, setPendingIds] = useState<ReadonlySet<string>>(() => new Set());
  const [sendFailure, setSendFailure] = useState<{
    body: string;
    key: string;
    failure: SafeFailure;
  } | null>(null);
  const [queued, setQueued] = useState<{ body: string; key: string } | null>(null);

  const [menuOpen, setMenuOpen] = useState(false);
  const [dialog, setDialog] = useState<"none" | "report" | "withdraw" | "takeover">("none");

  const [pauseBusy, setPauseBusy] = useState(false);
  const [pauseError, setPauseError] = useState<SafeFailure | null>(null);

  const [reportStage, setReportStage] = useState<ReportStage>("editing");
  const [reportCategory, setReportCategory] = useState<UserReportCategory>("harassment");
  const [reportDetail, setReportDetail] = useState("");
  const [reportError, setReportError] = useState<string | null>(null);

  const [withdrawBusy, setWithdrawBusy] = useState(false);
  const [withdrawError, setWithdrawError] = useState<SafeFailure | null>(null);

  const [takeoverBusy, setTakeoverBusy] = useState(false);
  const [takeoverError, setTakeoverError] = useState<SafeFailure | null>(null);

  const [approvalItem, setApprovalItem] = useState(approval);
  const [approvalDecision, setApprovalDecision] = useState<"approved" | "denied" | null>(null);
  const [approvalOutcome, setApprovalOutcome] = useState<ApprovalDecision | null>(null);
  const [approvalBusy, setApprovalBusy] = useState(false);
  const [approvalError, setApprovalError] = useState<SafeFailure | null>(null);
  const [approvalExpiredByServer, setApprovalExpiredByServer] = useState(false);

  const latestMessageRef = useRef<HTMLLIElement>(null);
  const disclosureSent = useRef(false);
  const resolvedSent = useRef(false);
  const initialShadowScan = useRef(false);
  const seenShadowMessages = useRef<Set<string>>(new Set());
  const crisisSent = useRef(false);
  const seenHolds = useRef<Set<string>>(new Set());
  const mergedServerMessages = useRef(serverMessages);

  const header = useMemo(() => conversationHeader(thread, currentUserId), [thread, currentUserId]);
  const orderedMessages = useMemo(() => chronological(messages), [messages]);
  const latestShadowMessageId = useMemo(() => {
    for (let index = orderedMessages.length - 1; index >= 0; index -= 1) {
      const message = orderedMessages[index];
      if (message === undefined || message.senderType !== "shadow") continue;
      const state = deliveryStatus(message);
      const heldOrBlocked = state === "held" || state === "blocked";
      if (heldOrBlocked && !isOwnMessage(message, currentUserId, thread.shadows)) continue;
      return message.id;
    }
    return undefined;
  }, [orderedMessages, currentUserId, thread.shadows]);

  const selfHarmHold = heldMessages.find(
    (hold) => hold.category === "self_harm" && hold.status !== "cleared",
  );
  const anyHeld = orderedMessages.some((message) => {
    const state = deliveryStatus(message);
    return state === "held" || state === "blocked";
  });

  const isPaused = status === "paused";
  const isClosed = status === "closed" || consentEnded;
  const canWrite = !isClosed && !isPaused;
  const approvalExpired =
    approvalItem !== null &&
    (approvalExpiredByServer || isApprovalExpired(approvalItem.approval, nowMs));

  const currentUserName =
    displayNameForUser(currentUserId, thread.users) ?? threadCopy.header.unknownOwner;
  const shadowName = thread.shadows[0]?.name ?? threadCopy.header.yourShadow;

  // Keep the clock current so an expiry that passes while the screen is open is honest.
  useEffect(() => {
    const timer = setInterval(() => setNowMs(Date.now()), 30_000);
    return () => clearInterval(timer);
  }, []);

  // A server revalidation can add messages that arrived after the first render; merge them without
  // discarding an optimistic message the user is still waiting on.
  useEffect(() => {
    if (mergedServerMessages.current === serverMessages) return;
    mergedServerMessages.current = serverMessages;
    setMessages((previous) => {
      const known = new Set(previous.map((message) => message.id));
      const additions = serverMessages.filter((message) => !known.has(message.id));
      return additions.length === 0 ? previous : [...previous, ...additions];
    });
  }, [serverMessages]);

  useEffect(() => {
    setStatus(thread.thread.status);
  }, [thread.thread.status]);

  // EVT-028: the agent disclosure is shown to a participant.
  useEffect(() => {
    if (disclosureSent.current) return;
    disclosureSent.current = true;
    telemetry.dispatch("disclosure_rendered", { kind: thread.thread.kind });
  }, [telemetry, thread.thread.kind]);

  // EVT-010: a shadow message is delivered. The first view reports the newest delivered shadow
  // message, and later merges report each new one once.
  useEffect(() => {
    const shadowMessages = orderedMessages.filter((message) => message.senderType === "shadow");
    if (!initialShadowScan.current) {
      initialShadowScan.current = true;
      const newest = shadowMessages[shadowMessages.length - 1];
      if (newest !== undefined) {
        telemetry.dispatch("shadow_message_sent", { kind: thread.thread.kind });
      }
      for (const message of shadowMessages) seenShadowMessages.current.add(message.id);
      return;
    }
    for (const message of shadowMessages) {
      if (seenShadowMessages.current.has(message.id)) continue;
      seenShadowMessages.current.add(message.id);
      telemetry.dispatch("shadow_message_sent", { kind: thread.thread.kind });
    }
  }, [orderedMessages, telemetry, thread.thread.kind]);

  // EVT-011: a thread ends with a confirmed outcome. A consent withdrawal closes it for a different
  // reason and is reported by EVT-022 instead.
  useEffect(() => {
    if (status !== "closed" || consentEnded || resolvedSent.current) return;
    resolvedSent.current = true;
    telemetry.dispatch("thread_resolved", { kind: thread.thread.kind });
  }, [status, consentEnded, telemetry, thread.thread.kind]);

  // EVT-024 and EVT-025: the safety check held a message, and crisis resources are displayed.
  useEffect(() => {
    for (const hold of heldMessages) {
      if (hold.status === "cleared" || seenHolds.current.has(hold.messageId)) continue;
      seenHolds.current.add(hold.messageId);
      const category = reportCategoryForHold(hold.category);
      if (category !== null) {
        telemetry.dispatch("safety_flag_raised", { category, status: hold.status });
      }
    }
    if (selfHarmHold !== undefined && !crisisSent.current) {
      crisisSent.current = true;
      telemetry.dispatch("crisis_resource_shown", { category: "self_harm" });
    }
  }, [heldMessages, selfHarmHold, telemetry]);

  // Center the latest agent message on first paint and after a send, so the declared visual focus
  // owns the view and the control that follows it (approval or composer) stays within reach.
  useEffect(() => {
    const target = latestMessageRef.current;
    if (target !== null && typeof target.scrollIntoView === "function") {
      target.scrollIntoView({ block: "center" });
    }
  }, [orderedMessages.length, latestShadowMessageId]);

  // A message queued while offline sends as soon as the browser reports a connection.
  useEffect(() => {
    if (!online || queued === null || !canWrite) return;
    const item = queued;
    setQueued(null);
    void deliver(item.body, item.key);
    // `deliver` and `canWrite` are render-scoped by design; the queued item and connection change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [online, queued, canWrite]);

  function openDialog(next: "report" | "withdraw" | "takeover"): void {
    setMenuOpen(false);
    if (next === "report") {
      setReportStage("editing");
      setReportError(null);
    }
    if (next === "withdraw") setWithdrawError(null);
    if (next === "takeover") setTakeoverError(null);
    setDialog(next);
  }

  function closeDialog(): void {
    setDialog("none");
    setReportStage("editing");
    setReportError(null);
    setWithdrawError(null);
    setTakeoverError(null);
  }

  async function deliver(body: string, key: string): Promise<void> {
    const temporaryId = `pending-${key}`;
    const temporary: Message = {
      id: temporaryId,
      threadId: thread.thread.id,
      senderType: "human",
      senderUserId: currentUserId,
      body,
      disclosureLabel: "",
      status: "sent",
      createdAt: new Date().toISOString(),
    };

    setMessages((previous) => [...previous, temporary]);
    setPendingIds((previous) => new Set(previous).add(temporaryId));
    setSending(true);
    setDraftError(null);

    let result: ActionResult<Message>;
    try {
      result = await sendThreadMessage({
        threadId: thread.thread.id,
        body,
        idempotencyKey: key,
      });
    } catch {
      result = { ok: false, failure: failureFromThrown() };
    }

    if (result.ok) {
      setSendFailure(null);
      setMessages((previous) => {
        // A revalidation can merge the confirmed message before this promise resolves; never leave
        // the optimistic copy and its server twin in the list.
        const withoutTemporary = previous.filter((message) => message.id !== temporaryId);
        if (withoutTemporary.some((message) => message.id === result.data.id)) {
          return withoutTemporary;
        }
        return [...withoutTemporary, result.data];
      });
    } else {
      setMessages((previous) => previous.filter((message) => message.id !== temporaryId));
      setSendFailure({ body, key, failure: result.failure });
    }

    setPendingIds((previous) => {
      const next = new Set(previous);
      next.delete(temporaryId);
      return next;
    });
    setSending(false);
  }

  function onSubmitMessage(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (!canWrite || sending) return;
    const body = draft.trim();
    if (body.length === 0) {
      setDraftError(threadCopy.composer.empty);
      return;
    }
    if (body.length > 4000) {
      setDraftError(threadCopy.composer.tooLong);
      return;
    }
    setDraftError(null);
    setSendFailure(null);
    setDraft("");
    const key = newIdempotencyKey();
    if (!online) {
      setQueued({ body, key });
      return;
    }
    void deliver(body, key);
  }

  function retrySend(): void {
    if (sendFailure === null) return;
    const item = sendFailure;
    setSendFailure(null);
    if (!online) {
      setQueued({ body: item.body, key: item.key });
      return;
    }
    void deliver(item.body, item.key);
  }

  async function togglePause(): Promise<void> {
    if (isClosed || pauseBusy) return;
    setPauseBusy(true);
    setPauseError(null);
    try {
      const result = await setThreadPaused({ threadId: thread.thread.id, paused: !isPaused });
      if (result.ok) setStatus(result.data.status);
      else setPauseError(result.failure);
    } catch {
      setPauseError(failureFromThrown());
    }
    setPauseBusy(false);
  }

  async function confirmTakeover(): Promise<void> {
    if (takeoverBusy) return;
    setTakeoverBusy(true);
    setTakeoverError(null);
    try {
      const result = await takeOverThread({ threadId: thread.thread.id });
      if (result.ok) {
        setTakenOver(true);
        setDialog("none");
        telemetry.dispatch("takeover_started", { kind: thread.thread.kind });
      } else {
        setTakeoverError(result.failure);
      }
    } catch {
      setTakeoverError(failureFromThrown());
    }
    setTakeoverBusy(false);
  }

  async function confirmWithdraw(): Promise<void> {
    if (friendship === null || withdrawBusy) return;
    setWithdrawBusy(true);
    setWithdrawError(null);
    try {
      const result = await withdrawThreadConsent({
        threadId: thread.thread.id,
        friendshipId: friendship.id,
      });
      if (result.ok) {
        setConsentEnded(true);
        setStatus("closed");
        setQueued(null);
        setDialog("none");
        telemetry.dispatch("consent_withdrawn", { shadowConsent: "none" });
      } else {
        setWithdrawError(result.failure);
      }
    } catch {
      setWithdrawError(failureFromThrown());
    }
    setWithdrawBusy(false);
  }

  async function submitReport(): Promise<void> {
    const detail = reportDetail.trim();
    if (detail.length === 0) {
      setReportError(threadCopy.report.validation);
      return;
    }
    setReportStage("submitting");
    setReportError(null);
    try {
      const result = await submitThreadReport({
        threadId: thread.thread.id,
        category: reportCategory,
        detail,
      });
      if (result.ok) {
        setReportStage("submitted");
        telemetry.dispatch("report_submitted", { category: reportCategory });
      } else {
        setReportStage("editing");
        setReportError(failureMessage(result.failure));
      }
    } catch {
      setReportStage("editing");
      setReportError(failureMessage(failureFromThrown()));
    }
  }

  async function decide(
    statusChoice: "approved" | "denied",
    edits?: ApprovalActionEdits,
  ): Promise<void> {
    if (approvalItem === null || approvalBusy) return;
    setApprovalBusy(true);
    setApprovalError(null);
    try {
      const result = await decideThreadApproval({
        threadId: thread.thread.id,
        approvalId: approvalItem.approval.id,
        status: statusChoice,
        idempotencyKey: newIdempotencyKey(),
        ...(edits === undefined ? {} : { edits }),
      });
      if (result.ok) {
        setApprovalDecision(statusChoice);
        setApprovalOutcome(result.data);
        telemetry.dispatch(statusChoice === "approved" ? "action_approved" : "action_denied", {
          category: approvalItem.action.category,
          riskLevel: approvalItem.action.riskLevel,
        });
      } else {
        if (result.failure.code === "conflict") setApprovalExpiredByServer(true);
        setApprovalError(result.failure);
      }
    } catch {
      setApprovalError(failureFromThrown());
    }
    setApprovalBusy(false);
  }

  function requestFreshAction(): void {
    setDraft(threadCopy.approval.freshMessage);
    setDraftError(null);
    const composer = document.getElementById("thread-composer");
    if (composer instanceof HTMLElement) composer.focus();
  }

  // Keep the sheet visible after the server drops the decided approval from the pending page, so
  // the owner sees the result instead of the sheet vanishing.
  useEffect(() => {
    if (approval === null) return;
    setApprovalItem((previous) =>
      previous !== null && previous.approval.id === approval.approval.id ? previous : approval,
    );
  }, [approval]);

  // A different approval is a fresh decision; the previous result must not appear on it. A null
  // prop means the decided request left the pending page, so the result stays on screen.
  const approvalId = approval?.approval.id ?? null;
  const previousApprovalId = useRef<string | null>(approvalId);
  useEffect(() => {
    if (approvalId !== null && approvalId !== previousApprovalId.current) {
      setApprovalDecision(null);
      setApprovalOutcome(null);
      setApprovalError(null);
      setApprovalExpiredByServer(false);
    }
    previousApprovalId.current = approvalId;
  }, [approvalId]);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col">
      <header className="sticky top-0 z-10 -mx-4 border-b border-border bg-surface px-4 py-4 tablet:-mx-6 tablet:px-6">
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-3">
          <Link
            href="/threads"
            className="w-fit rounded-sm font-body text-caption text-text-secondary underline decoration-1 underline-offset-2 hover:text-text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            {threadCopy.header.back}
          </Link>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="break-words font-display text-heading-1">{header.title}</h1>
                <Badge tone="accent" icon={<span aria-hidden="true">●</span>}>
                  {threadCopy.header.agent}
                </Badge>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                loading={pauseBusy}
                disabled={pauseBusy || isClosed}
                onClick={() => void togglePause()}
              >
                {isPaused ? threadCopy.header.resume : threadCopy.header.pause}
              </Button>
              <Button
                variant="ghost"
                aria-expanded={menuOpen}
                aria-controls="thread-options"
                onClick={() => setMenuOpen((open) => !open)}
                onKeyDown={(event) => {
                  if (event.key === "Escape") setMenuOpen(false);
                }}
              >
                {threadCopy.header.options}
              </Button>
            </div>
          </div>

          {menuOpen ? (
            <div
              id="thread-options"
              role="group"
              aria-label={threadCopy.header.options}
              className="flex flex-col gap-1 rounded-md border border-border bg-surface p-2 shadow-2"
              onKeyDown={(event) => {
                if (event.key === "Escape") setMenuOpen(false);
              }}
            >
              <Button variant="ghost" fullWidth onClick={() => openDialog("report")}>
                {threadCopy.header.report}
              </Button>
              {thread.thread.kind === "shadow_shadow" && friendship !== null && !consentEnded ? (
                <Button variant="ghost" fullWidth onClick={() => openDialog("withdraw")}>
                  {threadCopy.header.withdraw}
                </Button>
              ) : null}
              {thread.thread.kind === "shadow_shadow" && !takenOver && !isClosed ? (
                <Button variant="ghost" fullWidth onClick={() => openDialog("takeover")}>
                  {threadCopy.header.takeOver}
                </Button>
              ) : null}
              <Button
                variant="ghost"
                fullWidth
                disabled
                title={threadCopy.header.actionLogUnavailable}
              >
                {threadCopy.header.actionLog}
              </Button>
            </div>
          ) : null}
        </div>
      </header>

      <div className="flex flex-col gap-4 pt-4">
        <Alert tone="info" title={header.isOwnerShadow ? threadCopy.disclosure.ownerShadowTitle : threadCopy.disclosure.title}>
          <p>
            {header.isOwnerShadow
              ? fill(threadCopy.disclosure.ownerShadowBody, { shadow: shadowName })
              : fill(threadCopy.disclosure.body, {
                  owner: currentUserName,
                  friend: header.counterpart?.displayName ?? threadCopy.header.unknownFriend,
                })}
          </p>
        </Alert>

        {!online ? (
          <Alert tone="warning" title={threadCopy.offline.title}>
            <p>{threadCopy.offline.body}</p>
          </Alert>
        ) : null}

        {consentEnded ? (
          <Alert tone="warning" title={threadCopy.consentEnded.title}>
            <p>{threadCopy.consentEnded.body}</p>
          </Alert>
        ) : null}

        {takenOver ? (
          <Alert tone="success" title={threadCopy.takenOver.title}>
            <p>{threadCopy.takenOver.body}</p>
          </Alert>
        ) : null}

        {isPaused && !isClosed ? (
          <Alert tone="warning" title={threadCopy.paused.title}>
            <p>{threadCopy.paused.body}</p>
            {anyHeld ? <p className="mt-2">{threadCopy.paused.safety}</p> : null}
          </Alert>
        ) : null}

        {selfHarmHold !== undefined ? (
          <Alert
            tone="danger"
            title={threadCopy.crisis.title}
            action={
              <a
                href="https://988lifeline.org"
                target="_blank"
                rel="noreferrer"
                className="inline-flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label font-medium text-crimson-900 underline decoration-1 underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 tablet:min-h-0"
              >
                {threadCopy.crisis.link}
              </a>
            }
          >
            <p>{threadCopy.crisis.body}</p>
            <p className="mt-2">{threadCopy.crisis.hotline}</p>
            <p className="mt-2">{threadCopy.crisis.fallback}</p>
          </Alert>
        ) : null}

        {pauseError !== null ? (
          <Alert tone="danger" title={threadCopy.actions.generic}>
            <p>{failureMessage(pauseError)}</p>
          </Alert>
        ) : null}

        <MessageList
          thread={thread}
          messages={orderedMessages}
          currentUserId={currentUserId}
          locale={locale}
          timeZone={timeZone}
          heldMessages={heldMessages}
          pendingIds={pendingIds}
          latestShadowMessageId={latestShadowMessageId}
          latestMessageRef={latestMessageRef}
        />

        {approvalItem !== null ? (
          <ApprovalSheet
            approval={approvalItem}
            locale={locale}
            timeZone={timeZone}
            nowMs={nowMs}
            expired={approvalExpired}
            deciding={approvalBusy}
            decision={approvalDecision}
            outcome={approvalOutcome}
            error={approvalError}
            onDecide={(choice, edits) => void decide(choice, edits)}
            onRequestFresh={requestFreshAction}
          />
        ) : null}

        {queued !== null ? (
          <Alert
            tone="info"
            title={threadCopy.offline.queued}
            action={
              <Button variant="ghost" onClick={() => setQueued(null)}>
                {threadCopy.offline.discard}
              </Button>
            }
          />
        ) : null}

        {sendFailure !== null ? (
          <Alert
            tone="danger"
            title={threadCopy.actions.generic}
            action={
              <>
                <Button variant="secondary" onClick={retrySend}>
                  {threadCopy.error.retry}
                </Button>
                <Button variant="ghost" onClick={() => setSendFailure(null)}>
                  {threadCopy.actions.dismiss}
                </Button>
                {sendFailure.failure.code === "unauthenticated" ? (
                  <Link
                    href={retryHref(thread.thread.id)}
                    className="inline-flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label font-medium text-dusk-700 underline decoration-1 underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 tablet:min-h-0"
                  >
                    {threadCopy.error.signIn}
                  </Link>
                ) : null}
              </>
            }
          >
            <p>{failureMessage(sendFailure.failure)}</p>
          </Alert>
        ) : null}

        <form
          className="flex flex-col gap-2 rounded-lg border border-border bg-surface p-3 shadow-2"
          aria-busy={sending}
          onSubmit={onSubmitMessage}
        >
          <TextAreaField
            id="thread-composer"
            label={threadCopy.composer.label}
            placeholder={threadCopy.composer.placeholder}
            value={draft}
            onChange={(event) => {
              setDraft(event.target.value);
              if (draftError !== null) setDraftError(null);
            }}
            error={draftError ?? undefined}
            rows={3}
            maxLength={4000}
            disabled={!canWrite || sending}
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="max-w-prose font-body text-caption text-text-secondary">
              {isClosed
                ? threadCopy.composer.readOnly
                : isPaused
                  ? threadCopy.composer.paused
                  : online
                    ? ""
                    : threadCopy.composer.offlineNote}
            </p>
            <Button type="submit" loading={sending} disabled={!canWrite || sending}>
              {online ? threadCopy.composer.send : threadCopy.composer.queue}
            </Button>
          </div>
        </form>
      </div>

      <ReportDialog
        open={dialog === "report"}
        stage={reportStage}
        category={reportCategory}
        detail={reportDetail}
        error={reportError}
        onCategoryChange={setReportCategory}
        onDetailChange={setReportDetail}
        onSubmit={() => void submitReport()}
        onClose={closeDialog}
      />
      <WithdrawDialog
        open={dialog === "withdraw"}
        busy={withdrawBusy}
        error={withdrawError === null ? null : failureMessage(withdrawError)}
        onConfirm={() => void confirmWithdraw()}
        onClose={closeDialog}
      />
      <TakeoverDialog
        open={dialog === "takeover"}
        busy={takeoverBusy}
        error={takeoverError === null ? null : failureMessage(takeoverError)}
        onConfirm={() => void confirmTakeover()}
        onClose={closeDialog}
      />
    </div>
  );
}

export default ThreadScreen;
