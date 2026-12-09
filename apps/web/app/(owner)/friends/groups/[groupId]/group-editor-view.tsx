"use client";

/**
 * Screen 26, Group Editor (FEAT-005, Flow 10).
 *
 * The member list and each member's connection state own the screen; the name form and the delete
 * treatment stay quieter. Renames and removals refresh the server composition so every count and
 * summary follows the write. Adds pick one accepted friend at a time from a blocking sheet, and the
 * delete confirmation names both the memberships and the group-scoped rules it removes.
 */
import { useRouter } from "next/navigation";
import { useEffect, useId, useState, type FormEvent } from "react";

import { Alert } from "@/components/primitives/alert";
import { Badge } from "@/components/primitives/badge";
import { Button, ButtonLink } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { EmptyState } from "@/components/primitives/empty-state";
import { Field } from "@/components/primitives/field";
import { Input } from "@/components/primitives/input";
import { Icon } from "@/components/primitives/icon";

import { RetryButton } from "../../../home/notices";
import type {
  DeleteGroupResult,
  GroupFailureCode,
  GroupMemberResult,
  RenameGroupResult,
} from "../../action-types";
import { groupEditorCopy } from "../../copy";
import { groupNameIssue, normalizeGroupName, type GroupNameSource } from "../../group-name";
import type { GroupMemberView } from "../../group-members";
import { useOnline } from "../../use-online";

export type { GroupMemberView } from "../../group-members";

export interface AddableFriendView {
  readonly userId: string;
  readonly name: string;
}

export interface GroupEditorViewProps {
  readonly group: { readonly id: string; readonly name: string } | null;
  readonly members: readonly GroupMemberView[];
  /** Accepted friends, before the current memberships are subtracted. */
  readonly acceptedFriends: readonly AddableFriendView[];
  /** The owner's other groups; the current group's own name is not a duplicate. */
  readonly otherGroups: readonly GroupNameSource[];
  readonly groupRuleCount: number;
  readonly missing: boolean;
  readonly loadFailed: boolean;
  readonly retryHref: string;
  readonly onRename: (input: {
    groupId: string;
    name: string;
  }) => Promise<RenameGroupResult>;
  readonly onAddMember: (input: {
    groupId: string;
    userId: string;
  }) => Promise<GroupMemberResult>;
  readonly onRemoveMember: (input: {
    groupId: string;
    userId: string;
  }) => Promise<GroupMemberResult>;
  readonly onDelete: (groupId: string) => Promise<DeleteGroupResult>;
}

function failureMessage(code: GroupFailureCode, fallback: string): string {
  if (code === "offline" || code === "unavailable") {
    return "You're offline. Try again when you reconnect.";
  }
  if (code === "session") return "Your session ended. Sign in again to continue.";
  if (code === "missing") return groupEditorCopy.errors.missingTitle;
  return fallback;
}

export function GroupEditorView({
  group,
  members,
  acceptedFriends,
  otherGroups,
  groupRuleCount,
  missing,
  loadFailed,
  retryHref,
  onRename,
  onAddMember,
  onRemoveMember,
  onDelete,
}: GroupEditorViewProps) {
  const router = useRouter();
  const online = useOnline();
  const nameId = useId();
  const [draftName, setDraftName] = useState(group?.name ?? "");
  const [savedName, setSavedName] = useState(group?.name ?? "");
  const [pendingRename, setPendingRename] = useState(false);
  const [renameError, setRenameError] = useState(false);
  const [renameDuplicate, setRenameDuplicate] = useState<string | null>(null);
  const [addOpen, setAddOpen] = useState(false);
  const [addingUserId, setAddingUserId] = useState<string | null>(null);
  const [addError, setAddError] = useState<string | null>(null);
  const [busyMemberId, setBusyMemberId] = useState<string | null>(null);
  const [memberError, setMemberError] = useState<{ userId: string; message: string } | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(false);
  const [announcement, setAnnouncement] = useState("");

  useEffect(() => {
    if (group === null) return;
    setDraftName(group.name);
    setSavedName(group.name);
  }, [group?.id, group?.name]);

  const memberIds = new Set(members.map((member) => member.userId));
  const addable = acceptedFriends.filter((friend) => !memberIds.has(friend.userId));

  const issue = groupNameIssue(draftName, otherGroups);
  const duplicate = renameDuplicate !== null ? renameDuplicate : issue?.kind === "duplicate" ? issue.name : null;
  const nameError =
    duplicate !== null
      ? groupEditorCopy.name.duplicate(duplicate)
      : issue?.kind === "empty"
        ? groupEditorCopy.name.empty
        : issue?.kind === "too_long"
          ? groupEditorCopy.name.tooLong
          : undefined;
  const changed =
    normalizeGroupName(draftName) !== normalizeGroupName(savedName);
  const canSaveName =
    online && !pendingRename && changed && issue === null && duplicate === null;

  async function submitName(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (group === null || !canSaveName) return;

    setPendingRename(true);
    setRenameError(false);
    setRenameDuplicate(null);
    const result = await onRename({
      groupId: group.id,
      name: normalizeGroupName(draftName),
    });
    setPendingRename(false);

    if (result.ok) {
      setDraftName(result.group.name);
      setSavedName(result.group.name);
      setAnnouncement(groupEditorCopy.name.saved);
      router.refresh();
      return;
    }
    if (result.code === "duplicate") {
      setRenameDuplicate(result.duplicateName ?? normalizeGroupName(draftName));
      return;
    }
    setRenameError(true);
  }

  async function addMember(friend: AddableFriendView): Promise<void> {
    if (group === null || addingUserId !== null || !online) return;
    setAddingUserId(friend.userId);
    setAddError(null);
    const result = await onAddMember({ groupId: group.id, userId: friend.userId });
    setAddingUserId(null);
    if (!result.ok) {
      setAddError(failureMessage(result.code, groupEditorCopy.addSheet.error));
      return;
    }
    setAddOpen(false);
    setAnnouncement(groupEditorCopy.addSheet.added(friend.name));
    router.refresh();
  }

  async function removeMember(member: GroupMemberView): Promise<void> {
    if (group === null || busyMemberId !== null || !online) return;
    setBusyMemberId(member.userId);
    setMemberError(null);
    const result = await onRemoveMember({ groupId: group.id, userId: member.userId });
    setBusyMemberId(null);
    if (!result.ok) {
      setMemberError({
        userId: member.userId,
        message: failureMessage(result.code, groupEditorCopy.members.removeError),
      });
      return;
    }
    const name = member.connected && member.name !== null
      ? member.name
      : groupEditorCopy.members.unknownName;
    setAnnouncement(groupEditorCopy.members.removed(name));
    router.refresh();
  }

  async function confirmDelete(): Promise<void> {
    if (group === null || deleting) return;
    setDeleting(true);
    setDeleteError(false);
    const result = await onDelete(group.id);
    setDeleting(false);
    if (!result.ok) {
      setDeleteError(true);
      return;
    }
    router.push("/friends/groups");
  }

  if (missing) {
    return (
      <div className="flex flex-col gap-8">
        <ButtonLink href="/friends/groups" variant="ghost" className="w-fit pr-3">
          <Icon name="chevron-left" size="sm" />
          {groupEditorCopy.back}
        </ButtonLink>
        <EmptyState
          headingLevel={2}
          title={groupEditorCopy.errors.missingTitle}
          body={groupEditorCopy.errors.missingBody}
          action={
            <ButtonLink href="/friends/groups" variant="secondary">
              {groupEditorCopy.back}
            </ButtonLink>
          }
        />
      </div>
    );
  }

  if (loadFailed || group === null) {
    return (
      <div className="flex flex-col gap-8">
        <ButtonLink href="/friends/groups" variant="ghost" className="w-fit pr-3">
          <Icon name="chevron-left" size="sm" />
          {groupEditorCopy.back}
        </ButtonLink>
        <Alert
          tone="error"
          title={groupEditorCopy.errors.loadTitle}
          action={<RetryButton label={groupEditorCopy.errors.retry} />}
        >
          {groupEditorCopy.errors.loadBody}
        </Alert>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-5">
        <ButtonLink href="/friends/groups" variant="ghost" className="w-fit pr-3">
          <Icon name="chevron-left" size="sm" />
          {groupEditorCopy.back}
        </ButtonLink>
        <div className="flex flex-col gap-2">
          <h1 className="font-display text-display-2 text-text-primary">
            {group.name}
          </h1>
          <p className="max-w-2xl text-body-lg text-text-secondary">
            {groupEditorCopy.intro}
          </p>
        </div>
      </header>

      {online ? null : (
        <Alert tone="warning" title={groupEditorCopy.offline.title}>
          {groupEditorCopy.offline.body}
        </Alert>
      )}

      {announcement.length > 0 ? (
        <p role="status" aria-live="polite" className="text-caption text-sage-700">
          {announcement}
        </p>
      ) : null}

      <form
        className="flex max-w-2xl flex-col gap-4 border-b border-border pb-8"
        onSubmit={submitName}
        noValidate
      >
        <Field
          id={nameId}
          label={groupEditorCopy.name.label}
          hint={groupEditorCopy.name.hint}
          {...(nameError === undefined ? {} : { error: nameError })}
        >
          {(control) => (
            <Input
              {...control}
              name="groupName"
              value={draftName}
              autoComplete="off"
              disabled={pendingRename || !online}
              onChange={(event) => {
                setDraftName(event.target.value);
                setRenameError(false);
                setRenameDuplicate(null);
              }}
            />
          )}
        </Field>

        {renameError ? (
          <Alert tone="error">{groupEditorCopy.name.error}</Alert>
        ) : null}

        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="submit"
            variant="secondary"
            isPending={pendingRename}
            disabled={!canSaveName}
          >
            {pendingRename ? groupEditorCopy.name.saving : groupEditorCopy.name.save}
          </Button>
        </div>
      </form>

      <section aria-labelledby="group-members-heading" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-col gap-1">
            <h2 id="group-members-heading" className="font-display text-heading-1 text-text-primary">
              {groupEditorCopy.members.heading}
            </h2>
            <p className="font-mono text-caption text-text-secondary">
              {groupEditorCopy.members.count(members.length)}
            </p>
          </div>
          <Button
            onClick={() => {
              setAddError(null);
              setAddOpen(true);
            }}
            disabled={!online}
          >
            {groupEditorCopy.members.empty.action}
          </Button>
        </div>

        {members.length === 0 ? (
          <EmptyState
            headingLevel={3}
            title={groupEditorCopy.members.empty.title}
            body={groupEditorCopy.members.empty.body}
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  setAddError(null);
                  setAddOpen(true);
                }}
                disabled={!online}
              >
                {groupEditorCopy.members.empty.action}
              </Button>
            }
          />
        ) : (
          <ul className="flex flex-col border-t border-border">
            {members.map((member) => {
              // A membership outlives the friendship; without an accepted friendship the row
              // stands in "Former friend" for a name it no longer has (Screen 26, FEAT-005).
              const displayName = member.connected ? member.name : null;
              const connected = displayName !== null;
              const shownName = displayName ?? groupEditorCopy.members.unknownName;
              return (
                <li
                  key={member.userId}
                  className="flex flex-col gap-3 border-b border-border py-4"
                >
                  <div className="flex flex-col gap-3 phablet:flex-row phablet:items-center phablet:justify-between">
                    <div className="flex min-w-0 flex-col gap-1">
                      <span className="truncate text-label text-text-primary">
                        {shownName}
                      </span>
                      {connected ? (
                        <Badge tone="success">{groupEditorCopy.members.connected}</Badge>
                      ) : (
                        <span className="flex flex-col gap-1">
                          <Badge tone="warning">{groupEditorCopy.members.notConnected}</Badge>
                          <span className="text-caption text-text-secondary">
                            {groupEditorCopy.members.notConnectedNote}
                          </span>
                        </span>
                      )}
                    </div>
                    <Button
                      variant="ghost"
                      disabled={!online || busyMemberId !== null}
                      aria-label={groupEditorCopy.members.remove(shownName)}
                      onClick={() => void removeMember(member)}
                    >
                      {groupEditorCopy.members.removeAction}
                    </Button>
                  </div>
                  {memberError?.userId === member.userId ? (
                    <p role="alert" className="text-caption text-crimson-700">
                      {memberError.message}
                    </p>
                  ) : null}
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section className="flex flex-col gap-3 border-t border-border pt-8">
        <h2 className="font-display text-heading-2 text-text-primary">
          {groupEditorCopy.delete.action}
        </h2>
        <p className="max-w-2xl text-body text-text-secondary">
          {groupEditorCopy.delete.body(group.name, members.length, groupRuleCount)}
        </p>
        <Button
          variant="outline"
          className="w-fit"
          disabled={!online}
          onClick={() => {
            setDeleteError(false);
            setDeleteOpen(true);
          }}
        >
          {groupEditorCopy.delete.action}
        </Button>
      </section>

      <Dialog
        open={addOpen}
        onClose={() => {
          if (addingUserId === null) setAddOpen(false);
        }}
        title={groupEditorCopy.addSheet.title}
        description={groupEditorCopy.addSheet.intro}
        dismissLabel={groupEditorCopy.addSheet.dismiss}
        footer={
          <Button variant="ghost" onClick={() => setAddOpen(false)} disabled={addingUserId !== null}>
            {groupEditorCopy.addSheet.dismiss}
          </Button>
        }
      >
        {addError === null ? null : <Alert tone="error">{addError}</Alert>}
        {addable.length === 0 ? (
          <EmptyState
            headingLevel={3}
            title={groupEditorCopy.addSheet.empty.title}
            body={groupEditorCopy.addSheet.empty.body}
          />
        ) : (
          <ul className="flex flex-col border-t border-border">
            {addable.map((friend) => (
              <li
                key={friend.userId}
                className="flex items-center justify-between gap-4 border-b border-border py-3"
              >
                <span className="min-w-0 truncate text-label text-text-primary">
                  {friend.name}
                </span>
                <Button
                  variant="secondary"
                  isPending={addingUserId === friend.userId}
                  disabled={addingUserId !== null}
                  onClick={() => void addMember(friend)}
                >
                  {addingUserId === friend.userId
                    ? groupEditorCopy.addSheet.adding
                    : groupEditorCopy.addSheet.add(friend.name)}
                </Button>
              </li>
            ))}
          </ul>
        )}
      </Dialog>

      <Dialog
        open={deleteOpen}
        onClose={() => {
          if (!deleting) setDeleteOpen(false);
        }}
        title={groupEditorCopy.delete.dialogTitle(group.name)}
        description={groupEditorCopy.delete.body(
          group.name,
          members.length,
          groupRuleCount,
        )}
        dismissLabel={groupEditorCopy.delete.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleteOpen(false)} disabled={deleting}>
              {groupEditorCopy.delete.cancel}
            </Button>
            <Button
              variant="destructive"
              isPending={deleting}
              disabled={!online || deleting}
              onClick={() => void confirmDelete()}
            >
              {deleting ? groupEditorCopy.delete.deleting : groupEditorCopy.delete.confirm}
            </Button>
          </>
        }
      >
        {deleteError ? <Alert tone="error">{groupEditorCopy.delete.error}</Alert> : null}
      </Dialog>
    </div>
  );
}
