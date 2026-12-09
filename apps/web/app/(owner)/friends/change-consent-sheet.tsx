"use client";

/**
 * Screen 9 → Consent scope bottom sheet (FEAT-003, C-001 PATCH /v1/friendships/{friendshipId}).
 *
 * Only the owner who granted consent reaches this sheet; it starts on the current scope, states
 * what each choice allows, and warns that setting none closes the open conversation. The save maps
 * the contract's typed failures to one inline sentence and keeps the sheet open on failure, so the
 * owner can see the previous scope rather than a screen that silently changed.
 */
import { useId, useState } from "react";

import { Alert, Button, Dialog } from "../../../components/primitives";
import { cx } from "../../../lib/cn";
import { focusRing } from "../../../components/primitives/focus";

import { updateFriendshipConsentAction } from "./actions";
import type { ActionFailureCode } from "./action-types";
import { friendsCopy, requestsCopy, type ConsentChoice } from "./copy";
import { useOnline } from "./use-online";

const CHOICES: readonly ConsentChoice[] = ["one_time", "persistent", "none"];

function failureCopy(code: ActionFailureCode): string {
  if (code === "offline") return requestsCopy.actionErrors.offline;
  if (code === "session") return requestsCopy.actionErrors.session;
  if (code === "forbidden") return requestsCopy.actionErrors.forbidden;
  return friendsCopy.consentSheet.saveError;
}

export interface ChangeConsentSheetProps {
  readonly friendshipId: string;
  readonly name: string;
  readonly current: ConsentChoice;
  readonly open: boolean;
  /** Closes the sheet; the caller only closes it while no save is in flight. */
  readonly onClose: () => void;
  /** Called after the gateway confirms the new scope. */
  readonly onSaved: (choice: ConsentChoice) => void;
}

export function ChangeConsentSheet({
  friendshipId,
  name,
  current,
  open,
  onClose,
  onSaved,
}: ChangeConsentSheetProps) {
  const online = useOnline();
  const [choice, setChoice] = useState<ConsentChoice>(current);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const groupName = useId();

  async function save(): Promise<void> {
    if (busy) return;
    setBusy(true);
    setError(null);
    const result = await updateFriendshipConsentAction({
      friendshipId,
      shadowConsent: choice,
    });
    setBusy(false);
    if (!result.ok) {
      setError(failureCopy(result.code));
      return;
    }
    onSaved(choice);
  }

  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose();
      }}
      title={friendsCopy.consentSheet.title(name)}
      description={friendsCopy.consentSheet.body}
      dismissLabel={friendsCopy.consentSheet.cancel}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={busy}>
            {friendsCopy.consentSheet.cancel}
          </Button>
          <Button
            variant="secondary"
            onClick={() => void save()}
            isPending={busy}
            disabled={!online}
          >
            {busy ? friendsCopy.consentSheet.saving : friendsCopy.consentSheet.save}
          </Button>
        </>
      }
    >
      <fieldset className="flex flex-col gap-2">
        <legend className="pb-2 text-label text-text-primary">
          {friendsCopy.consentSheet.legend}
        </legend>
        {CHOICES.map((candidate) => {
          const selected = choice === candidate;
          const option = friendsCopy.consentSheet.options[candidate];
          return (
            <label
              key={candidate}
              className={cx(
                "flex cursor-pointer items-start gap-3 rounded-md border p-4 transition-colors duration-150 motion-reduce:transition-none",
                selected
                  ? "border-dusk-500 bg-dusk-100"
                  : "border-border bg-surface hover:bg-surface-secondary",
                (busy || !online) && "cursor-not-allowed opacity-60",
              )}
            >
              <input
                type="radio"
                name={groupName}
                value={candidate}
                checked={selected}
                disabled={busy || !online}
                onChange={() => {
                  setChoice(candidate);
                  setError(null);
                }}
                className={cx("mt-1 size-icon-sm accent-dusk-700", focusRing)}
              />
              <span className="flex min-w-0 flex-col gap-1">
                <span className="text-label text-text-primary">{option.label}</span>
                <span className="text-caption text-text-secondary">{option.description}</span>
              </span>
            </label>
          );
        })}
      </fieldset>

      {online ? null : (
        <p role="status" className="text-caption text-text-secondary">
          {friendsCopy.consentSheet.offline}
        </p>
      )}

      {error === null ? null : <Alert tone="error">{error}</Alert>}
    </Dialog>
  );
}
