"use client";

import Link from "next/link";
import { useId, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { Badge } from "@/components/primitives/badge";
import { Button } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { EmptyState } from "@/components/primitives/empty-state";
import { Field } from "@/components/primitives/field";
import { Icon } from "@/components/primitives/icon";
import { Select } from "@/components/primitives/select";
import { TextArea } from "@/components/primitives/text-area";
import { focusRing } from "@/components/primitives/focus";
import { cx } from "@/lib/cn";

import { ScreenHeader } from "../screen-header";
import { memoryCopy } from "../copy";
import {
  formatDateTime,
  memoryKindLabel,
  memoryStatusLabel,
  type MemoryKind,
  type ShadowMemory,
} from "../format";
import { useOnline } from "../use-online";
import type { ActionResult } from "../types";

export interface MemoryViewProps {
  readonly memories: readonly ShadowMemory[];
  readonly locale: string;
  readonly timeZone: string;
  readonly onCreate: (input: {
    kind: MemoryKind;
    content: string;
  }) => Promise<ActionResult>;
  readonly onUpdate: (input: {
    memoryId: string;
    content: string;
  }) => Promise<ActionResult>;
  /** Activates a proposed memory with the statement as it stands (Screen 17 → Proposed). */
  readonly onConfirm: (input: {
    memoryId: string;
    content: string;
  }) => Promise<ActionResult>;
  readonly onDelete: (memoryId: string) => Promise<ActionResult>;
}

const KINDS: readonly MemoryKind[] = ["preference", "boundary", "relationship", "fact"];
const MAX_CONTENT = 500;

/**
 * Confirm is the one action a proposed memory adds (Screen 17 → Memory row, Proposed). It keeps
 * its strings here because the shared settings catalog belongs to another task's paths.
 */
const confirmCopy = {
  action: "Confirm memory",
  pending: "Confirming memory",
  confirmed: "Memory confirmed.",
  error: "The memory could not be confirmed.",
} as const;

function isKind(value: string): value is MemoryKind {
  return KINDS.some((kind) => kind === value);
}

function hasSource(memory: ShadowMemory): boolean {
  return (
    memory.sourceThreadId !== undefined &&
    memory.sourceThreadId !== null &&
    memory.sourceThreadId.length > 0
  );
}

function MemoryRow({
  memory,
  online,
  locale,
  timeZone,
  onOpen,
}: {
  readonly memory: ShadowMemory;
  readonly online: boolean;
  readonly locale: string;
  readonly timeZone: string;
  readonly onOpen: () => void;
}) {
  const kind = memoryKindLabel(memory.kind);
  const status = memoryStatusLabel(memory.status);
  const sourceThreadId = memory.sourceThreadId;
  const updated = memoryCopy.updated(
    formatDateTime(memory.updatedAt, locale, timeZone),
  );
  const body = (
    <>
      <span className="flex flex-wrap items-center gap-2">
        <Badge>{kind}</Badge>
        {status === undefined ? null : (
          <Badge tone={memory.status === "proposed" ? "warning" : "accent"}>
            {status}
          </Badge>
        )}
        <span className="ml-auto flex items-center gap-3 text-caption text-text-secondary">
          <span>{updated}</span>
          {online ? (
            <span className="text-dusk-700" aria-hidden="true">
              {memoryCopy.editLabel}
            </span>
          ) : null}
        </span>
      </span>
      <span className="mt-2 block text-body-lg text-text-primary">{memory.content}</span>
      <span className="mt-2 flex items-center gap-2 text-caption text-text-secondary">
        <Icon
          name={hasSource(memory) ? "conversations" : "info"}
          size="sm"
        />
        {hasSource(memory) ? memoryCopy.source : memoryCopy.sourceRemoved}
      </span>
    </>
  );

  return (
    <li className="flex flex-col gap-1 border-t border-border">
      {online ? (
        <button
          type="button"
          onClick={onOpen}
          className={cx(
            "flex w-full min-h-button-height flex-col rounded-md px-3 py-3 text-left transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
            focusRing,
          )}
        >
          {body}
        </button>
      ) : (
        <div className="flex flex-col px-3 py-3 opacity-70" aria-disabled="true">
          {body}
        </div>
      )}
      {hasSource(memory) && sourceThreadId !== undefined && sourceThreadId !== null ? (
        <Link
          href={`/threads/${sourceThreadId}`}
          className={cx(
            "ml-3 inline-flex min-h-button-height w-fit items-center rounded-md pr-3 text-label text-dusk-700 transition-colors duration-150 motion-reduce:transition-none hover:text-dusk-900",
            focusRing,
          )}
        >
          {memoryCopy.openSource}
        </Link>
      ) : null}
    </li>
  );
}

function MemoryEditor({
  memory,
  online,
  onClose,
  onSave,
  onConfirm,
  onRequestDelete,
}: {
  readonly memory: ShadowMemory | null;
  readonly online: boolean;
  readonly onClose: () => void;
  readonly onSave: (input: {
    memoryId: string | null;
    kind: MemoryKind;
    content: string;
  }) => Promise<ActionResult>;
  readonly onConfirm: (input: {
    memoryId: string;
    content: string;
  }) => Promise<ActionResult>;
  readonly onRequestDelete: () => void;
}) {
  const formId = useId();
  const kindId = useId();
  const contentId = useId();
  const [kind, setKind] = useState<MemoryKind>(memory?.kind ?? "preference");
  const [content, setContent] = useState(memory?.content ?? "");
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const trimmed = content.trim();
  const tooLong = content.length > MAX_CONTENT;
  const empty = trimmed.length === 0;
  const canSave = online && !pending && !tooLong && !empty;

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSave) return;
    setPending(true);
    setFailure(null);
    const result = await onSave({
      memoryId: memory?.id ?? null,
      kind,
      content: trimmed,
    });
    setPending(false);
    if (result.ok) {
      onClose();
      return;
    }
    setFailure(memoryCopy.errors.save);
  }

  async function confirm(): Promise<void> {
    if (memory === null || !canSave) return;
    setPending(true);
    setFailure(null);
    const result = await onConfirm({ memoryId: memory.id, content: trimmed });
    setPending(false);
    if (result.ok) {
      onClose();
      return;
    }
    setFailure(confirmCopy.error);
  }

  return (
    <Dialog
      open
      onClose={() => {
        if (!pending) onClose();
      }}
      title={memory === null ? memoryCopy.addTitle : memoryCopy.editTitle}
      dismissLabel={memoryCopy.cancel}
      footer={
        <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-between">
          {memory === null ? (
            <span />
          ) : (
            <Button
              variant="ghost"
              type="button"
              disabled={pending}
              onClick={onRequestDelete}
            >
              {memoryCopy.delete}
            </Button>
          )}
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button variant="ghost" type="button" disabled={pending} onClick={onClose}>
              {memoryCopy.cancel}
            </Button>
            {memory?.status === "proposed" ? (
              <>
                <Button
                  type="submit"
                  form={formId}
                  variant="outline"
                  disabled={!canSave}
                >
                  {memoryCopy.save}
                </Button>
                <Button
                  type="button"
                  isPending={pending}
                  disabled={!canSave}
                  onClick={() => {
                    void confirm();
                  }}
                >
                  {pending ? confirmCopy.pending : confirmCopy.action}
                </Button>
              </>
            ) : (
              <Button
                type="submit"
                form={formId}
                isPending={pending}
                disabled={!canSave}
              >
                {pending ? memoryCopy.saving : memoryCopy.save}
              </Button>
            )}
          </div>
        </div>
      }
    >
      <form id={formId} className="flex flex-col gap-4" onSubmit={submit} noValidate>
        {memory === null ? (
          <Field id={kindId} label={memoryCopy.kindLabel}>
            {(control) => (
              <Select
                {...control}
                name="kind"
                value={kind}
                disabled={pending}
                onChange={(event) => {
                  const next = event.target.value;
                  if (isKind(next)) setKind(next);
                }}
              >
                {KINDS.map((value) => (
                  <option key={value} value={value}>
                    {memoryKindLabel(value)}
                  </option>
                ))}
              </Select>
            )}
          </Field>
        ) : (
          <div className="flex items-center gap-2">
            <span className="text-label text-text-primary">{memoryCopy.kindLabel}</span>
            <Badge>{memoryKindLabel(memory.kind)}</Badge>
          </div>
        )}

        <Field
          id={contentId}
          label={memoryCopy.contentLabel}
          hint={memoryCopy.contentHint}
          {...(tooLong
            ? { error: memoryCopy.longError }
            : empty && content.length > 0
              ? { error: memoryCopy.contentError }
              : {})}
        >
          {(control) => (
            <TextArea
              {...control}
              name="content"
              rows={5}
              value={content}
              disabled={pending}
              onChange={(event) => {
                setContent(event.target.value);
                setFailure(null);
              }}
            />
          )}
        </Field>
        <p
          className={
            tooLong
              ? "text-caption text-crimson-500"
              : "text-caption text-text-secondary"
          }
          aria-live="polite"
        >
          {memoryCopy.count(content.length)}
        </p>

        {failure === null ? null : <Alert tone="error">{failure}</Alert>}
        {online ? null : (
          <p className="text-caption text-text-secondary">{memoryCopy.offline.body}</p>
        )}
      </form>
    </Dialog>
  );
}

/**
 * Screen 17: the memory statement and its source own each row; grouping, editing overlays, and the
 * add action stay quiet around them.
 *
 * Long content blocks Save rather than truncating the owner's words; the delete confirmation
 * explains that retrieval stops within seven days (FEAT-002).
 */
export function MemoryView({
  memories,
  locale,
  timeZone,
  onCreate,
  onUpdate,
  onConfirm,
  onDelete,
}: MemoryViewProps) {
  const router = useRouter();
  const online = useOnline();
  const listHeadingId = useId();
  const [editor, setEditor] = useState<{ memory: ShadowMemory | null } | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ShadowMemory | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteFailed, setDeleteFailed] = useState(false);

  const groups = KINDS.map((kind) => ({
    kind,
    items: memories.filter((memory) => memory.kind === kind),
  })).filter((group) => group.items.length > 0);

  async function save(input: {
    memoryId: string | null;
    kind: MemoryKind;
    content: string;
  }): Promise<ActionResult> {
    const result =
      input.memoryId === null
        ? await onCreate({ kind: input.kind, content: input.content })
        : await onUpdate({ memoryId: input.memoryId, content: input.content });
    if (result.ok) {
      setNotice(memoryCopy.saved);
      router.refresh();
    }
    return result;
  }

  async function confirmMemory(input: {
    memoryId: string;
    content: string;
  }): Promise<ActionResult> {
    const result = await onConfirm(input);
    if (result.ok) {
      setNotice(confirmCopy.confirmed);
      router.refresh();
    }
    return result;
  }

  async function confirmDelete(): Promise<void> {
    if (deleteTarget === null || deleting) return;
    setDeleting(true);
    setDeleteFailed(false);
    const result = await onDelete(deleteTarget.id);
    setDeleting(false);
    if (result.ok) {
      setDeleteTarget(null);
      setNotice(memoryCopy.deleted);
      router.refresh();
      return;
    }
    setDeleteFailed(true);
  }

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/settings"
        backLabel={memoryCopy.back}
        title={memoryCopy.title}
        intro={memoryCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={memoryCopy.offline.title}>
          {memoryCopy.offline.body}
        </Alert>
      )}

      {notice === null ? null : (
        <Alert
          tone="success"
          action={
            <Button variant="ghost" type="button" onClick={() => setNotice(null)}>
              {memoryCopy.dismiss}
            </Button>
          }
        >
          {notice}
        </Alert>
      )}

      {memories.length === 0 ? (
        <EmptyState
          headingLevel={2}
          title={memoryCopy.empty.title}
          body={memoryCopy.empty.body}
          action={
            online ? (
              <Button
                variant="secondary"
                type="button"
                onClick={() => setEditor({ memory: null })}
              >
                {memoryCopy.empty.action}
              </Button>
            ) : (
              <Button variant="secondary" type="button" disabled>
                {memoryCopy.empty.action}
              </Button>
            )
          }
        />
      ) : (
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id={listHeadingId} className="font-display text-heading-1 text-text-primary">
              {memoryCopy.listHeading}
            </h2>
            <Button
              variant="secondary"
              type="button"
              disabled={!online}
              onClick={() => setEditor({ memory: null })}
            >
              {memoryCopy.add}
            </Button>
          </div>

          {groups.map((group) => (
            <section key={group.kind} aria-labelledby={`${listHeadingId}-${group.kind}`}>
              <h3
                id={`${listHeadingId}-${group.kind}`}
                className="font-display text-heading-2 text-text-primary"
              >
                {memoryCopy.groupHeading(memoryKindLabel(group.kind))}
              </h3>
              <ul>
                {group.items.map((memory) => (
                  <MemoryRow
                    key={memory.id}
                    memory={memory}
                    online={online}
                    locale={locale}
                    timeZone={timeZone}
                    onOpen={() => setEditor({ memory })}
                  />
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}

      {editor === null ? null : (
        <MemoryEditor
          memory={editor.memory}
          online={online}
          onClose={() => setEditor(null)}
          onSave={save}
          onConfirm={confirmMemory}
          onRequestDelete={() => {
            if (editor.memory !== null) {
              setDeleteTarget(editor.memory);
              setEditor(null);
            }
          }}
        />
      )}

      <Dialog
        open={deleteTarget !== null}
        onClose={() => {
          if (!deleting) setDeleteTarget(null);
        }}
        title={memoryCopy.deleteDialog.title}
        description={memoryCopy.deleteDialog.body}
        dismissLabel={memoryCopy.deleteDialog.cancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={deleting}
              onClick={() => setDeleteTarget(null)}
            >
              {memoryCopy.deleteDialog.cancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              isPending={deleting}
              disabled={!online || deleting}
              onClick={confirmDelete}
            >
              {deleting ? memoryCopy.deleting : memoryCopy.deleteDialog.confirm}
            </Button>
          </div>
        }
      >
        {deleteFailed ? <Alert tone="error">{memoryCopy.errors.delete}</Alert> : null}
      </Dialog>
    </div>
  );
}
