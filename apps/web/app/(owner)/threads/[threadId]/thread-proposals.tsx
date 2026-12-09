"use client";

/**
 * Screen 8's owner-shadow hub (FEAT-004, Flow 12).
 *
 * A proposal the shadow makes is decided here: Send opens the friend thread with the draft as its
 * first agent-labelled message, Edit saves the draft before anything leaves the owner's side, and
 * Cancel opens nothing and says so. Consent and policy decide which controls appear (Screen 8 →
 * Thread proposal card). A confirmed proposal becomes the spawned thread card, and the approval a
 * spawned thread raises is surfaced beside it so the owner reaches the decision from this
 * conversation.
 */
import { useRouter } from "next/navigation";
import { useEffect, useId, useState, type FormEvent } from "react";

import {
  Alert,
  Badge,
  Button,
  ButtonLink,
  Dialog,
  Field,
  TextArea,
  type BadgeTone,
} from "../../../../components/primitives";
import {
  cancelThreadProposal,
  saveThreadProposalDraft,
  sendThreadProposal,
} from "./actions";
import { threadCopy } from "./thread-copy";
import { formatCost, formatDateTime } from "./thread-format";
import { formatRelative } from "../../home/format";
import { RetryButton } from "../../home/notices";
import type {
  ProposalView,
  SpawnedApprovalView,
  SpawnedThreadView,
} from "./thread-proposals-model";

const MAX_DRAFT = 4000;

function consentLabel(consent: ProposalView["consent"]): string {
  if (consent === "none") return threadCopy.proposal.consentNone;
  return consent === "one_time"
    ? threadCopy.proposal.consentOneTime
    : threadCopy.proposal.consentPersistent;
}

function consentTone(consent: ProposalView["consent"]): BadgeTone {
  return consent === "none" ? "warning" : "success";
}

function pauseLabel(thread: SpawnedThreadView): string {
  if (thread.pauseCauses.includes("safety")) return threadCopy.spawned.pausedForSafety;
  if (thread.pauseCauses.includes("provider")) return threadCopy.spawned.pausedForProvider;
  return threadCopy.spawned.paused;
}

function spawnedTone(status: SpawnedThreadView["status"]): BadgeTone {
  if (status === "active") return "accent";
  return status === "paused" ? "warning" : "neutral";
}

function spawnedStatusLabel(thread: SpawnedThreadView): string {
  if (thread.status === "closed") return threadCopy.spawned.closed;
  return thread.status === "paused"
    ? pauseLabel(thread)
    : threadCopy.spawned.active;
}

/** The friend thread a confirmed proposal opened (Screen 8 → Spawned thread card). */
function SpawnedThreadCard({
  item,
  locale,
  now,
}: {
  readonly item: ProposalView & { readonly spawned: SpawnedThreadView };
  readonly locale: string;
  readonly now: number;
}) {
  const when = formatRelative(
    item.spawned.lastMessageAt,
    new Date(now),
    locale,
    "",
  );
  return (
    <article
      id={`spawned-thread-${item.spawned.id}`}
      aria-labelledby={`spawned-thread-heading-${item.spawned.id}`}
      className="mt-4 flex flex-col gap-3 rounded-md border border-sage-300 bg-sage-100 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-mono text-caption text-sage-900">
          {threadCopy.spawned.regionLabel}
        </p>
        <Badge tone={spawnedTone(item.spawned.status)}>
          {spawnedStatusLabel(item.spawned)}
        </Badge>
      </div>

      <h3
        id={`spawned-thread-heading-${item.spawned.id}`}
        className="text-heading-2 text-text-primary"
      >
        {threadCopy.spawned.with.replace("{name}", item.recipientName)}
      </h3>

      <p className="font-mono text-caption text-text-secondary">
        {when.length === 0
          ? threadCopy.spawned.noActivity
          : threadCopy.spawned.latest.replace("{when}", when)}
      </p>

      <div>
        <ButtonLink variant="outline" href={`/threads/${item.spawned.id}`}>
          {threadCopy.spawned.open}
        </ButtonLink>
      </div>
    </article>
  );
}

/** A confirmed proposal whose thread did not load: the friend stays named, the status retries. */
function SpawnedThreadErrorCard({ item }: { readonly item: ProposalView }) {
  return (
    <article
      aria-labelledby={`spawned-thread-error-${item.id}`}
      className="mt-4 flex flex-col gap-3 rounded-md border border-border bg-surface p-4"
    >
      <p className="font-mono text-caption text-text-secondary">
        {threadCopy.spawned.regionLabel}
      </p>
      <h3
        id={`spawned-thread-error-${item.id}`}
        className="text-heading-2 text-text-primary"
      >
        {threadCopy.spawned.with.replace("{name}", item.recipientName)}
      </h3>
      <Alert
        tone="error"
        title={threadCopy.spawned.errorTitle}
        action={<RetryButton label={threadCopy.spawned.retry} />}
      >
        {threadCopy.spawned.errorBody}
      </Alert>
    </article>
  );
}

/** The action a spawned thread waits on, with the way into its decision (Screen 8 → Approval card). */
function SpawnedApprovalCard({
  item,
  locale,
  timeZone,
  now,
}: {
  readonly item: SpawnedApprovalView;
  readonly locale: string;
  readonly timeZone: string;
  readonly now: number;
}) {
  const expires = Date.parse(item.approval.expiresAt);
  const expired =
    item.approval.status === "pending" &&
    Number.isFinite(expires) &&
    expires <= now;
  const pending = item.approval.status === "pending" && !expired;

  return (
    <section
      aria-labelledby={`spawned-approval-heading-${item.approval.id}`}
      className="mt-4 flex flex-col gap-3 rounded-md border border-clay-300 bg-clay-100 p-4"
    >
      <p className="font-mono text-caption text-clay-900">
        {threadCopy.spawnedApproval.regionLabel}
      </p>
      <h3
        id={`spawned-approval-heading-${item.approval.id}`}
        className="text-heading-2 text-text-primary"
      >
        {pending
          ? threadCopy.spawnedApproval.readyTitle
          : expired
            ? threadCopy.spawnedApproval.expiredTitle
            : item.approval.status === "denied"
              ? threadCopy.spawnedApproval.denied
              : threadCopy.spawnedApproval.approved}
      </h3>

      <div className="flex flex-col gap-1">
        <p className="text-body-lg text-text-primary">{item.action.description}</p>
        <p className="flex flex-wrap items-center gap-x-3 font-mono text-caption text-text-secondary">
          <span>{threadCopy.approval.categories[item.action.category]}</span>
          <span className="text-text-primary">
            {formatCost(item.action.costCents, locale)}
          </span>
          {pending ? (
            <span>
              {threadCopy.spawnedApproval.expires.replace(
                "{when}",
                formatDateTime(item.approval.expiresAt, locale, timeZone),
              )}
            </span>
          ) : null}
        </p>
      </div>

      {expired ? (
        <p className="text-body text-text-secondary">
          {threadCopy.spawnedApproval.expiredBody}
        </p>
      ) : pending ? (
        <p className="text-body text-text-secondary">
          {threadCopy.spawnedApproval.body}
        </p>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {pending ? (
          <ButtonLink href={`/threads/${item.threadId}#thread-approval`}>
            {threadCopy.spawnedApproval.review}
          </ButtonLink>
        ) : null}
        <ButtonLink
          variant="outline"
          href={`/threads/${item.threadId}`}
        >
          {threadCopy.spawnedApproval.open}
        </ButtonLink>
      </div>
    </section>
  );
}

type CardState = "idle" | "sending" | "cancelling" | "error" | "cancelError";

function ProposedCard({
  threadId,
  item,
  shadowName,
  onSent,
  onCancelled,
}: {
  readonly threadId: string;
  readonly item: ProposalView;
  readonly shadowName: string;
  readonly onSent: (proposalId: string, spawned: SpawnedThreadView, name: string) => void;
  readonly onCancelled: (proposalId: string) => void;
}) {
  const router = useRouter();
  const [state, setState] = useState<CardState>("idle");
  const [draft, setDraft] = useState(item.draftBody);
  const [editing, setEditing] = useState(false);
  const [editDraft, setEditDraft] = useState(item.draftBody);
  const [editPending, setEditPending] = useState(false);
  const [editError, setEditError] = useState(false);
  const formId = useId();

  const consentBlocked = item.consent === "none";
  const sendDisabled =
    item.policyBlocked || consentBlocked || state === "sending" || state === "cancelling";
  const busy = state === "sending" || state === "cancelling";
  const editDisabled = busy || item.policyBlocked;
  const editTooLong = editDraft.length > MAX_DRAFT;
  const editEmpty = editDraft.trim().length === 0;
  const canSaveEdit = !editPending && !editTooLong && !editEmpty;

  async function send(): Promise<void> {
    if (sendDisabled) return;
    setState("sending");
    const result = await sendThreadProposal({
      threadId,
      proposalId: item.id,
    });
    if (!result.ok) {
      setState("error");
      return;
    }
    setState("idle");
    onSent(
      item.id,
      {
        id: result.data.thread.id,
        status: result.data.thread.status,
        lastMessageAt: result.data.thread.lastMessageAt,
        pauseCauses: [...result.data.thread.pauseCauses],
      },
      item.recipientName,
    );
    router.refresh();
  }

  async function cancel(): Promise<void> {
    if (busy) return;
    setState("cancelling");
    const result = await cancelThreadProposal({
      threadId,
      proposalId: item.id,
    });
    if (!result.ok) {
      setState("cancelError");
      return;
    }
    setState("idle");
    onCancelled(item.id);
    router.refresh();
  }

  function openEditor(): void {
    setEditDraft(draft);
    setEditError(false);
    setEditing(true);
  }

  function closeEditor(): void {
    if (editPending) return;
    setEditing(false);
    setEditError(false);
  }

  async function saveEdit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSaveEdit) return;
    setEditPending(true);
    setEditError(false);
    const result = await saveThreadProposalDraft({
      threadId,
      proposalId: item.id,
      draftBody: editDraft,
    });
    setEditPending(false);
    if (!result.ok) {
      setEditError(true);
      return;
    }
    setDraft(result.data.draftBody);
    setEditing(false);
    router.refresh();
  }

  return (
    <article
      id={`thread-proposal-${item.id}`}
      aria-labelledby={`thread-proposal-heading-${item.id}`}
      aria-busy={busy || undefined}
      className="mt-4 flex flex-col gap-3 rounded-md border border-dusk-300 bg-dusk-100 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-mono text-caption text-dusk-700">
          {threadCopy.proposal.regionLabel}
        </p>
        <Badge tone={consentTone(item.consent)}>{consentLabel(item.consent)}</Badge>
      </div>

      <h3
        id={`thread-proposal-heading-${item.id}`}
        className="text-heading-2 text-text-primary"
      >
        {threadCopy.proposal.heading.replace("{name}", item.recipientName)}
      </h3>

      {item.policyBlocked ? (
        <Alert tone="warning" title={threadCopy.proposal.blockedTitle}>
          {item.policyReason ??
            threadCopy.proposal.blockedBody.replace("{name}", item.recipientName)}
        </Alert>
      ) : consentBlocked ? (
        <Alert tone="warning">
          {threadCopy.proposal.consentNoneBody.replace("{name}", item.recipientName)}
        </Alert>
      ) : null}

      <div className="flex flex-col gap-1">
        <p className="text-caption text-text-secondary">
          {threadCopy.proposal.draftLabel}
        </p>
        <p className="max-w-prose text-body-lg text-text-primary">{draft}</p>
      </div>

      {state === "error" ? (
        <Alert
          tone="error"
          title={threadCopy.proposal.errorTitle}
          action={
            <Button
              variant="outline"
              onClick={() => {
                void send();
              }}
            >
              {threadCopy.proposal.retry}
            </Button>
          }
        >
          {threadCopy.proposal.errorBody}
        </Alert>
      ) : null}

      {state === "cancelError" ? (
        <Alert
          tone="error"
          title={threadCopy.proposal.cancelErrorTitle}
          action={
            <Button
              variant="outline"
              onClick={() => {
                void cancel();
              }}
            >
              {threadCopy.proposal.retry}
            </Button>
          }
        >
          {threadCopy.proposal.cancelErrorBody}
        </Alert>
      ) : null}

      <div className="flex flex-wrap items-center gap-2">
        {item.policyBlocked ? null : (
          <Button isPending={state === "sending"} disabled={sendDisabled} onClick={() => void send()}>
            {state === "sending" ? threadCopy.proposal.sending : threadCopy.proposal.send}
          </Button>
        )}
        {editDisabled ? null : (
          <Button variant="outline" onClick={openEditor}>
            {threadCopy.proposal.edit}
          </Button>
        )}
        <Button
          variant="ghost"
          isPending={state === "cancelling"}
          disabled={busy}
          onClick={() => void cancel()}
        >
          {state === "cancelling" ? threadCopy.proposal.cancelling : threadCopy.proposal.cancel}
        </Button>
      </div>

      <p role="status" aria-live="polite" className="text-caption text-text-secondary">
        {state === "sending" ? threadCopy.proposal.sending : ""}
      </p>

      <Dialog
        open={editing}
        onClose={closeEditor}
        title={threadCopy.proposal.editorTitle}
        description={threadCopy.proposal.editorBody.replace("{shadow}", shadowName)}
        dismissLabel={threadCopy.proposal.editorCancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={editPending}
              onClick={closeEditor}
            >
              {threadCopy.proposal.editorCancel}
            </Button>
            <Button type="submit" form={formId} isPending={editPending} disabled={!canSaveEdit}>
              {editPending ? threadCopy.proposal.editorSaving : threadCopy.proposal.editorSave}
            </Button>
          </div>
        }
      >
        <form id={formId} className="flex flex-col gap-4" onSubmit={saveEdit}>
          {editError ? (
            <Alert tone="error">{threadCopy.proposal.editorError}</Alert>
          ) : null}
          <Field
            id={`proposal-draft-${item.id}`}
            label={threadCopy.proposal.editorField}
            hint={threadCopy.proposal.editorCount(editDraft.length)}
            {...(editTooLong
              ? { error: threadCopy.proposal.editorTooLong }
              : editEmpty
                ? { error: threadCopy.proposal.editorEmpty }
                : {})}
          >
            {(control) => (
              <TextArea
                {...control}
                value={editDraft}
                onChange={(event) => setEditDraft(event.target.value)}
                maxLength={MAX_DRAFT}
                rows={5}
                disabled={editPending}
              />
            )}
          </Field>
        </form>
      </Dialog>
    </article>
  );
}

export interface ThreadProposalsProps {
  readonly threadId: string;
  readonly items: readonly ProposalView[];
  readonly approvals: readonly SpawnedApprovalView[];
  readonly approvalsError: boolean;
  readonly shadowName: string;
  readonly locale: string;
  readonly timeZone: string;
  /** ISO instant captured by the server so the first client render matches hydration. */
  readonly initialNow: string;
}

export function ThreadProposals({
  threadId,
  items,
  approvals,
  approvalsError,
  shadowName,
  locale,
  timeZone,
  initialNow,
}: ThreadProposalsProps) {
  const [now, setNow] = useState(() => Date.parse(initialNow));
  const [settled, setSettled] = useState<ReadonlySet<string>>(new Set());
  const [sent, setSent] = useState<ReadonlyMap<string, SpawnedThreadView>>(new Map());
  const [status, setStatus] = useState("");

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  const visible = items.filter((item) => !settled.has(item.id));
  const cards = visible.filter((item) => !item.cancelled);
  const hasSpawned = cards.some(
    (item) => item.spawned !== null || sent.has(item.id),
  );
  // A cancelled proposal leaves no card; when it is the newest thing in the conversation, one
  // quiet line says nothing was sent (Screen 8 → Cancel proposal, Flow 12 alternate path C).
  const newestCancelled = visible[0]?.cancelled === true;
  const notice = newestCancelled ? threadCopy.proposal.cancelled : status;

  function handleSent(proposalId: string, spawned: SpawnedThreadView, name: string): void {
    setSent((current) => new Map(current).set(proposalId, spawned));
    setStatus(threadCopy.proposal.sent.replace("{name}", name));
  }

  function handleCancelled(proposalId: string): void {
    setSettled((current) => new Set(current).add(proposalId));
    setStatus(threadCopy.proposal.cancelled);
  }

  if (cards.length === 0 && !approvalsError && notice.length === 0) return null;

  return (
    <div className="flex flex-col">
      {cards.map((item) => {
        const spawned = sent.get(item.id) ?? item.spawned;
        if (spawned !== null) {
          return (
            <SpawnedThreadCard
              key={item.id}
              item={{ ...item, spawned }}
              locale={locale}
              now={now}
            />
          );
        }
        if (item.confirmed) {
          return <SpawnedThreadErrorCard key={item.id} item={item} />;
        }
        return (
          <ProposedCard
            key={item.id}
            threadId={threadId}
            item={item}
            shadowName={shadowName}
            onSent={handleSent}
            onCancelled={handleCancelled}
          />
        );
      })}

      {cards
        .filter((item) => sent.has(item.id) || item.spawned !== null)
        .flatMap((item) => {
          const spawned = sent.get(item.id) ?? item.spawned;
          if (spawned === null) return [];
          return approvals
            .filter((approval) => approval.threadId === spawned.id)
            .map((approval) => (
              <SpawnedApprovalCard
                key={approval.approval.id}
                item={approval}
                locale={locale}
                timeZone={timeZone}
                now={now}
              />
            ));
        })}

      {approvalsError && hasSpawned ? (
        <Alert
          tone="error"
          title={threadCopy.spawnedApproval.errorTitle}
          action={<RetryButton label={threadCopy.spawnedApproval.retry} />}
          className="mt-4"
        >
          {threadCopy.spawnedApproval.errorBody}
        </Alert>
      ) : null}

      <p role="status" aria-live="polite" className="mt-2 text-caption text-text-secondary">
        {notice}
      </p>
    </div>
  );
}
