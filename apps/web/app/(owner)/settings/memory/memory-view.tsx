"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  Alert,
  Badge,
  Button,
  Card,
  Dialog,
  EmptyState,
  SelectField,
  TextAreaField,
} from "../../../../components/primitives";

import { memoryCopy } from "../copy";
import {
  formatDateTime,
  memoryKindLabel,
  memorySource,
  memoryStatusLabel,
  type MemoryKind,
  type ShadowMemory,
} from "../format";
import { useOnline } from "../use-online";
import {
  createMemoryAction,
  deleteMemoryAction,
  updateMemoryAction,
} from "./memory-actions";

const KINDS: readonly MemoryKind[] = ["preference", "boundary", "relationship", "fact"];

export interface MemoryViewProps {
  memories: readonly ShadowMemory[];
  failed: boolean;
  locale: string;
  timeZone: string;
}

/**
 * Screen 17: Shadow memory.
 *
 * The memory statement and its source own the list; the kind and update time stay quiet metadata.
 * The same sheet adds and edits, because the contract's create takes a kind and the update changes
 * only the statement. Deleting opens its own confirmation and explains the retrieval window.
 */
export function MemoryView({ memories, failed, locale, timeZone }: MemoryViewProps) {
  const router = useRouter();
  const pathname = usePathname();
  const online = useOnline();

  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<ShadowMemory | undefined>();
  const [kind, setKind] = useState<MemoryKind>("fact");
  const [content, setContent] = useState("");
  const [sheetError, setSheetError] = useState<string | undefined>();
  const [status, setStatus] = useState<string | undefined>();
  const [deleteTarget, setDeleteTarget] = useState<ShadowMemory | undefined>();
  const [deleteError, setDeleteError] = useState<string | undefined>();
  const [pending, startSave] = useTransition();
  const [deletePending, startDelete] = useTransition();

  const sheetOpen = adding || editing !== undefined;
  const tooLong = content.length > 500;
  const contentEmpty = content.trim().length === 0;
  const canSave = online && !pending && !tooLong && !contentEmpty;

  const closeSheet = () => {
    if (pending) return;
    setAdding(false);
    setEditing(undefined);
    setSheetError(undefined);
  };

  const openAdd = () => {
    setAdding(true);
    setEditing(undefined);
    setKind("fact");
    setContent("");
    setSheetError(undefined);
  };

  const openEdit = (memory: ShadowMemory) => {
    setEditing(memory);
    setAdding(false);
    setKind(memory.kind);
    setContent(memory.content);
    setSheetError(undefined);
  };

  const reauthenticate = () => {
    router.push(`/welcome?next=${encodeURIComponent(pathname)}`);
  };

  const save = () => {
    if (!canSave) return;
    setSheetError(undefined);
    startSave(async () => {
      const result =
        editing === undefined
          ? await createMemoryAction({ kind, content })
          : await updateMemoryAction({ memoryId: editing.id, content });

      if (result.ok) {
        setAdding(false);
        setEditing(undefined);
        setStatus(memoryCopy.saved);
        router.refresh();
        return;
      }
      if (result.code === "unauthenticated") {
        reauthenticate();
        return;
      }
      setSheetError(memoryCopy.errors.save);
    });
  };

  const confirmDelete = () => {
    if (deleteTarget === undefined) return;
    setDeleteError(undefined);
    startDelete(async () => {
      const result = await deleteMemoryAction(deleteTarget.id);
      if (result.ok) {
        setDeleteTarget(undefined);
        setStatus(memoryCopy.deleted);
        router.refresh();
        return;
      }
      if (result.code === "unauthenticated") {
        reauthenticate();
        return;
      }
      setDeleteError(memoryCopy.errors.delete);
    });
  };

  const source = editing === undefined ? undefined : memorySource(editing);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-col gap-2">
          <Link
            href="/settings"
            className="w-fit rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            {memoryCopy.back}
          </Link>
          <h1 className="font-display text-display-2">{memoryCopy.title}</h1>
          <p className="max-w-xl font-body text-body text-text-secondary">
            {memoryCopy.intro}
          </p>
        </div>
        <Button type="button" variant="secondary" disabled={!online} onClick={openAdd}>
          {memoryCopy.add}
        </Button>
      </header>

      {online ? null : (
        <Alert tone="warning" title={memoryCopy.offline.title}>
          {memoryCopy.offline.body}
        </Alert>
      )}

      {status === undefined ? null : (
        <Alert tone="success" title={status} />
      )}

      {failed ? (
        <Alert
          tone="danger"
          title={memoryCopy.errors.title}
          action={
            <Link
              href="/settings/memory"
              className="rounded-sm font-body text-label text-dusk-700 underline underline-offset-4"
            >
              {memoryCopy.errors.retry}
            </Link>
          }
        >
          {memoryCopy.errors.body}
        </Alert>
      ) : memories.length === 0 ? (
        <EmptyState
          title={memoryCopy.empty.title}
          action={
            <Button type="button" variant="primary" disabled={!online} onClick={openAdd}>
              {memoryCopy.empty.action}
            </Button>
          }
        >
          {memoryCopy.empty.body}
        </EmptyState>
      ) : (
        <Card>
          <ul className="flex flex-col gap-2">
            {memories.map((memory) => {
              const sourceInfo = memorySource(memory);
              const kindLabel = memoryKindLabel(memory.kind);
              const statusLabel = memoryStatusLabel(memory.status);
              return (
                <li key={memory.id}>
                  <button
                    type="button"
                    disabled={!online}
                    onClick={() => openEdit(memory)}
                    className="flex w-full flex-col gap-1 rounded-md border border-border px-4 py-3 text-left transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 disabled:cursor-not-allowed disabled:opacity-60 motion-reduce:transition-none"
                  >
                    <span className="flex flex-wrap items-center gap-2">
                      <span className="font-body text-label font-medium text-text-primary">
                        {kindLabel}
                      </span>
                      {statusLabel === undefined ? null : (
                        <Badge tone={memory.status === "proposed" ? "accent" : "warning"}>
                          {statusLabel}
                        </Badge>
                      )}
                      {sourceInfo.threadId === undefined ? null : (
                        <span className="font-body text-caption text-text-secondary">
                          {memoryCopy.source}
                        </span>
                      )}
                    </span>
                    <span className="font-body text-body-lg text-text-primary">
                      {memory.content}
                    </span>
                    <span className="font-body text-caption text-text-secondary">
                      {memoryCopy.updated(
                        formatDateTime(memory.updatedAt, locale, timeZone),
                      )}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
      )}

      {sheetOpen ? (
      <Dialog
        open={sheetOpen}
        className="m-auto"
        onClose={closeSheet}
        title={editing === undefined ? memoryCopy.addTitle : memoryCopy.editTitle}
        footer={
          <div className="flex w-full flex-wrap items-center justify-between gap-2">
            {editing === undefined ? (
              <span />
            ) : (
              <Button
                type="button"
                variant="outline"
                className="text-crimson-700"
                disabled={pending || !online}
                onClick={() => {
                  setDeleteTarget(editing);
                  setDeleteError(undefined);
                  setAdding(false);
                  setEditing(undefined);
                }}
              >
                {memoryCopy.delete}
              </Button>
            )}
            <div className="flex flex-wrap justify-end gap-2">
              <Button type="button" variant="ghost" disabled={pending} onClick={closeSheet}>
                {memoryCopy.cancel}
              </Button>
              <Button
                type="button"
                variant="primary"
                loading={pending}
                disabled={!canSave}
                onClick={save}
              >
                {pending ? memoryCopy.saving : memoryCopy.save}
              </Button>
            </div>
          </div>
        }
      >
        <div className="flex flex-col gap-4">
          {editing === undefined ? (
            <SelectField
              label={memoryCopy.kindLabel}
              value={kind}
              disabled={pending}
              onChange={(event) => setKind(event.target.value as MemoryKind)}
            >
              {KINDS.map((item) => (
                <option key={item} value={item}>
                  {memoryKindLabel(item)}
                </option>
              ))}
            </SelectField>
          ) : (
            <p className="font-body text-label text-text-primary">
              {memoryCopy.kindLabel}: {memoryKindLabel(editing.kind)}
            </p>
          )}

          <div className="flex flex-col gap-1">
            <TextAreaField
              label={memoryCopy.contentLabel}
              value={content}
              rows={5}
              disabled={pending}
              hint={memoryCopy.contentHint}
              error={
                tooLong
                  ? memoryCopy.longError
                  : contentEmpty
                    ? memoryCopy.contentError
                    : undefined
              }
              onChange={(event) => setContent(event.target.value)}
            />
            <p
              className={
                tooLong
                  ? "text-right font-body text-caption text-crimson-700"
                  : "text-right font-body text-caption text-text-secondary"
              }
            >
              {memoryCopy.count(content.length)}
            </p>
          </div>

          {editing === undefined ? null : source?.threadId === undefined ? (
            <p className="font-body text-caption text-text-secondary">
              {memoryCopy.sourceRemoved}
            </p>
          ) : (
            <Link
              href={`/threads/${encodeURIComponent(source.threadId)}`}
              className="w-fit rounded-sm font-body text-label text-dusk-700 underline underline-offset-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
            >
              {memoryCopy.source}
            </Link>
          )}

          {sheetError === undefined ? null : (
            <Alert tone="danger" title={sheetError} />
          )}
        </div>
      </Dialog>
      ) : null}

      {deleteTarget !== undefined ? (
      <Dialog
        open={deleteTarget !== undefined}
        className="m-auto"
        onClose={() => {
          if (!deletePending) setDeleteTarget(undefined);
        }}
        title={memoryCopy.deleteDialog.title}
        footer={
          <>
            <Button
              type="button"
              variant="ghost"
              disabled={deletePending}
              onClick={() => setDeleteTarget(undefined)}
            >
              {memoryCopy.deleteDialog.cancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              loading={deletePending}
              onClick={confirmDelete}
            >
              {deletePending ? memoryCopy.deleting : memoryCopy.deleteDialog.confirm}
            </Button>
          </>
        }
      >
        <p>{memoryCopy.deleteDialog.body}</p>
        {deleteError === undefined ? null : (
          <Alert tone="danger" title={deleteError} className="mt-3" />
        )}
      </Dialog>
      ) : null}
    </div>
  );
}
