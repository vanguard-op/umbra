"use client";

/**
 * The Group name sheet shared by Screens 25 and 13 (FEAT-005, Flow 10).
 *
 * A route-local component rather than a primitive because the two calling screens are the only
 * owners of the flow: Screen 25 creates a group and opens its editor, Screen 13 creates one and
 * returns with it selected in the scope. The sheet blocks until it is saved or dismissed, disables
 * Save for an empty, over-long, or duplicate name, and keeps the typed name when the write fails.
 */
import { useEffect, useId, useState, type FormEvent } from "react";

import { Alert } from "@/components/primitives/alert";
import { Button } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { Field } from "@/components/primitives/field";
import { Input } from "@/components/primitives/input";

import type { components } from "../../../lib/api/schema";

import type { CreateGroupResult, GroupFailureCode } from "./action-types";
import { groupsCopy } from "./copy";
import {
  GROUP_NAME_MAX_LENGTH,
  groupNameIssue,
  normalizeGroupName,
  type GroupNameSource,
} from "./group-name";

export interface GroupNameDialogProps {
  readonly open: boolean;
  readonly onClose: () => void;
  /** Every group the owner already has; a matching name keeps Save disabled. */
  readonly existing: readonly GroupNameSource[];
  readonly onCreate: (input: { name: string }) => Promise<CreateGroupResult>;
  readonly onCreated: (group: components["schemas"]["FriendGroup"]) => void;
  /** The owner's connection state; a sheet opened offline still explains why Save waits. */
  readonly online?: boolean;
}

function failureCopy(code: GroupFailureCode): string {
  if (code === "offline" || code === "unavailable") return groupsCopy.nameSheet.offline;
  if (code === "missing") return groupsCopy.nameSheet.error;
  return groupsCopy.nameSheet.error;
}

export function GroupNameDialog({
  open,
  onClose,
  existing,
  onCreate,
  onCreated,
  online = true,
}: GroupNameDialogProps) {
  const formId = useId();
  const inputId = useId();
  const [name, setName] = useState("");
  const [touched, setTouched] = useState(false);
  const [pending, setPending] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [serverDuplicate, setServerDuplicate] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setName("");
    setTouched(false);
    setPending(false);
    setServerError(null);
    setServerDuplicate(null);
  }, [open]);

  const issue = groupNameIssue(name, existing);
  const localError =
    issue === null
      ? undefined
      : issue.kind === "empty"
        ? groupsCopy.nameSheet.empty
        : issue.kind === "too_long"
          ? groupsCopy.nameSheet.tooLong
          : groupsCopy.nameSheet.duplicate(issue.name);
  const error =
    serverDuplicate !== null
      ? groupsCopy.nameSheet.duplicate(serverDuplicate)
      : touched
        ? localError
        : undefined;
  const canSave = online && !pending && issue === null && serverDuplicate === null;

  function resetServerState(): void {
    setServerError(null);
    setServerDuplicate(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSave) return;

    setPending(true);
    resetServerState();
    const result = await onCreate({ name: normalizeGroupName(name) });
    setPending(false);

    if (result.ok) {
      onCreated(result.group);
      return;
    }
    if (result.code === "duplicate") {
      setServerDuplicate(result.duplicateName ?? normalizeGroupName(name));
      return;
    }
    setServerError(failureCopy(result.code));
  }

  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!pending) onClose();
      }}
      title={groupsCopy.nameSheet.title}
      description={groupsCopy.nameSheet.intro}
      dismissLabel={groupsCopy.nameSheet.cancel}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={pending}>
            {groupsCopy.nameSheet.cancel}
          </Button>
          <Button
            type="submit"
            form={formId}
            isPending={pending}
            disabled={!canSave}
          >
            {pending ? groupsCopy.nameSheet.saving : groupsCopy.nameSheet.save}
          </Button>
        </>
      }
    >
      <form id={formId} className="flex flex-col gap-4" onSubmit={submit} noValidate>
        {online ? null : (
          <Alert tone="warning">{groupsCopy.nameSheet.offline}</Alert>
        )}

        <Field
          id={inputId}
          label={groupsCopy.nameSheet.field}
          hint={groupsCopy.nameSheet.hint}
          {...(error === undefined ? {} : { error })}
        >
          {(control) => (
            <Input
              {...control}
              name="groupName"
              value={name}
              autoComplete="off"
              disabled={pending}
              onChange={(event) => {
                setName(event.target.value);
                setTouched(true);
                resetServerState();
              }}
            />
          )}
        </Field>
        <p className="font-mono text-caption text-text-secondary" aria-live="polite">
          {groupsCopy.nameSheet.count(normalizeGroupName(name).length)}
        </p>

        {serverError === null ? null : <Alert tone="error">{serverError}</Alert>}
      </form>
    </Dialog>
  );
}
