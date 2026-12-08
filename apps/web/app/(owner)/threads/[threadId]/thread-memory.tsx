"use client";

/**
 * Screen 8's memory proposal (FEAT-002, Flow 7).
 *
 * The card sits after the reply that followed the owner's statement. Confirm activates the memory,
 * Edit opens the statement editor and saves the edited text as active, and Dismiss marks the
 * memory deleted and removes the card. Each write keeps the card's declared states: saving with
 * the controls disabled, saved with the remembered statement and a link to Shadow Memory, and an
 * inline error that leaves the statement proposed and retries the failed decision.
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useState, type FormEvent } from "react";

import {
  Alert,
  Badge,
  Button,
  Dialog,
  Field,
  TextArea,
} from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";

import {
  confirmThreadMemory,
  dismissThreadMemory,
  saveThreadMemory,
} from "./actions";
import type { MemoryProposalItem } from "./thread-memory-model";
import { threadCopy } from "./thread-copy";

const MAX_CONTENT = 500;

type CardState = "idle" | "saving" | "error";

function SourceLine({ label }: { readonly label: string | null }) {
  if (label === null) return null;
  return (
    <p className="text-caption text-text-secondary">
      {threadCopy.memory.source(label)}
    </p>
  );
}

/**
 * The proposed card. Dismiss removes the card without a reminder; confirm becomes Saved through
 * the parent so the card keeps its statement and links to Shadow Memory.
 */
function ProposalCard({
  threadId,
  item,
  onEdit,
  onSaved,
  onDismissed,
}: {
  readonly threadId: string;
  readonly item: MemoryProposalItem;
  readonly onEdit: (item: MemoryProposalItem) => void;
  readonly onSaved: (item: MemoryProposalItem) => void;
  readonly onDismissed: (memoryId: string) => void;
}) {
  const router = useRouter();
  const [state, setState] = useState<CardState>("idle");
  const [retried, setRetried] = useState<"confirm" | "dismiss">("confirm");

  async function decide(decision: "confirm" | "dismiss"): Promise<void> {
    if (state === "saving") return;
    setRetried(decision);
    setState("saving");
    const result =
      decision === "confirm"
        ? await confirmThreadMemory({ threadId, memoryId: item.id })
        : await dismissThreadMemory({ threadId, memoryId: item.id });

    if (!result.ok) {
      setState("error");
      return;
    }
    if (decision === "dismiss") {
      onDismissed(item.id);
    } else {
      onSaved(item);
    }
    router.refresh();
  }

  const saving = state === "saving";

  return (
    <article
      id={`memory-proposal-${item.id}`}
      aria-labelledby={`memory-proposal-heading-${item.id}`}
      aria-busy={saving || undefined}
      className="mt-4 flex flex-col gap-3 rounded-md border border-dusk-300 bg-dusk-100 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-mono text-caption text-dusk-700">
          {threadCopy.memory.label}
        </p>
        <Badge tone="warning">{item.kindLabel}</Badge>
        <SourceLine label={item.sourceLabel} />
      </div>

      <h3
        id={`memory-proposal-heading-${item.id}`}
        className="text-heading-2 text-text-primary"
      >
        {threadCopy.memory.heading}
      </h3>
      <p className="max-w-prose text-body-lg text-text-primary">{item.content}</p>

      {state === "error" ? (
        <Alert
          tone="error"
          title={threadCopy.memory.errorTitle}
          action={
            <Button
              variant="outline"
              onClick={() => {
                void decide(retried);
              }}
            >
              {threadCopy.memory.retry}
            </Button>
          }
        >
          {threadCopy.memory.errorBody}
        </Alert>
      ) : null}

      <div className="flex flex-wrap items-center gap-2">
        <Button
          isPending={saving}
          disabled={saving}
          onClick={() => {
            void decide("confirm");
          }}
        >
          {saving ? threadCopy.memory.saving : threadCopy.memory.confirm}
        </Button>
        <Button
          variant="outline"
          disabled={saving}
          onClick={() => onEdit(item)}
        >
          {threadCopy.memory.edit}
        </Button>
        <Button
          variant="ghost"
          disabled={saving}
          onClick={() => {
            void decide("dismiss");
          }}
        >
          {threadCopy.memory.dismiss}
        </Button>
      </div>

      <p role="status" aria-live="polite" className="text-caption text-text-secondary">
        {saving ? threadCopy.memory.savingStatus : ""}
      </p>
    </article>
  );
}

/** A confirmed memory keeps its statement in place and links to the screen that lists it. */
function SavedCard({ item }: { readonly item: MemoryProposalItem }) {
  return (
    <article
      id={`memory-proposal-${item.id}`}
      className="mt-4 flex flex-col gap-2 rounded-md border border-sage-300 bg-sage-100 p-4"
    >
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="success">{threadCopy.memory.savedBadge}</Badge>
        <Badge>{item.kindLabel}</Badge>
      </div>
      <p className="max-w-prose text-body-lg text-text-primary">{item.content}</p>
      <Link
        href="/settings/memory"
        className="w-fit rounded-sm text-label text-dusk-700 underline-offset-2 hover:underline"
      >
        {threadCopy.memory.viewMemory}
      </Link>
    </article>
  );
}

export interface MemoryProposalsProps {
  readonly threadId: string;
  readonly items: readonly MemoryProposalItem[];
}

/**
 * The proposal cards for one thread. An item that is saved, dismissed, or hidden in this session
 * never falls back to its proposed form when stale props arrive during a refresh.
 */
export function MemoryProposals({ threadId, items }: MemoryProposalsProps) {
  const router = useRouter();
  const formId = useId();
  const counterId = useId();
  const [editor, setEditor] = useState<MemoryProposalItem | null>(null);
  const [draft, setDraft] = useState("");
  const [editorPending, setEditorPending] = useState(false);
  const [editorError, setEditorError] = useState(false);
  const [saved, setSaved] = useState<MemoryProposalItem[]>([]);
  const [settled, setSettled] = useState<ReadonlySet<string>>(new Set());

  const visible = items.filter((item) => !settled.has(item.id));
  const tooLong = draft.length > MAX_CONTENT;
  const empty = draft.trim().length === 0;
  const canSave = !editorPending && !tooLong && !empty;

  function markSettled(memoryId: string): void {
    setSettled((current) => new Set(current).add(memoryId));
  }

  function handleSaved(item: MemoryProposalItem): void {
    markSettled(item.id);
    setSaved((current) =>
      current.some((entry) => entry.id === item.id) ? current : [...current, item],
    );
  }

  function openEditor(item: MemoryProposalItem): void {
    setEditor(item);
    setDraft(item.content);
    setEditorError(false);
  }

  function closeEditor(): void {
    if (editorPending) return;
    setEditor(null);
    setEditorError(false);
  }

  async function saveEdit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (editor === null || !canSave) return;
    const content = draft.trim();

    setEditorPending(true);
    setEditorError(false);
    const result = await saveThreadMemory({
      threadId,
      memoryId: editor.id,
      content,
    });
    setEditorPending(false);

    if (!result.ok) {
      setEditorError(true);
      return;
    }
    handleSaved({ ...editor, content });
    setEditor(null);
    router.refresh();
  }

  if (visible.length === 0 && saved.length === 0) return null;

  return (
    <div className="flex flex-col">
      {visible.map((item) => (
        <ProposalCard
          key={item.id}
          threadId={threadId}
          item={item}
          onEdit={openEditor}
          onSaved={handleSaved}
          onDismissed={markSettled}
        />
      ))}

      {saved.map((item) => (
        <SavedCard key={item.id} item={item} />
      ))}

      <Dialog
        open={editor !== null}
        onClose={closeEditor}
        title={threadCopy.memory.editTitle}
        description={threadCopy.memory.editBody}
        dismissLabel={threadCopy.memory.cancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={editorPending}
              onClick={closeEditor}
            >
              {threadCopy.memory.cancel}
            </Button>
            <Button type="submit" form={formId} isPending={editorPending} disabled={!canSave}>
              {editorPending ? threadCopy.memory.saving : threadCopy.memory.save}
            </Button>
          </div>
        }
      >
        <form id={formId} className="flex flex-col gap-4" onSubmit={saveEdit} noValidate>
          <Field
            id={counterId}
            label={threadCopy.memory.editLabel}
            hint={threadCopy.memory.editHint}
            {...(tooLong
              ? { error: threadCopy.memory.longError }
              : empty && draft.length > 0
                ? { error: threadCopy.memory.emptyError }
                : {})}
          >
            {(control) => (
              <TextArea
                {...control}
                value={draft}
                rows={5}
                disabled={editorPending}
                onChange={(event) => {
                  setDraft(event.target.value);
                  setEditorError(false);
                }}
              />
            )}
          </Field>
          <p
            className={cx(
              "text-caption",
              tooLong ? "text-crimson-500" : "text-text-secondary",
            )}
            aria-live="polite"
          >
            {threadCopy.memory.count(draft.length)}
          </p>
          {editorError ? (
            <Alert tone="error">{threadCopy.memory.editError}</Alert>
          ) : null}
        </form>
      </Dialog>
    </div>
  );
}
