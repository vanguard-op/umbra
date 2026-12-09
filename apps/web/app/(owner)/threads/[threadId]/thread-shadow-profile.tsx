"use client";

/**
 * Screen 8 → Shadow profile bottom sheet (FEAT-009, FEAT-010; C-001).
 *
 * The thread header's identity block opens it. In a friend thread it names the counterpart's
 * shadow and the person that shadow speaks for, states that it is an automated agent, and offers
 * the same Report, Block or Unblock, and Withdraw consent choices as the thread menu. In an
 * owner-shadow conversation it names the owner's own shadow, states who it acts for, and links to
 * Voice settings with no contact actions.
 *
 * Every declared state renders from the thread and friendship the screen already read: blocked,
 * unavailable, ended, consent none, and a failed contact-state read. A failed read still names the
 * shadow and the owner and keeps the automated-agent line, with a retry and no contact action.
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

import {
  Alert,
  Button,
  Dialog,
  buttonClassName,
} from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";

import { useOnline } from "../../friends/use-online";
import { RetryButton } from "../../home/notices";
import { unblockThreadPerson } from "./actions";
import { ThreadActionDialogs, type ThreadActionDialog } from "./thread-action-dialogs";
import { fill, threadCopy } from "./thread-copy";
import { failureMessage, type ShadowProfileIdentity } from "./thread-format";
import type { Block, FriendshipConsent } from "./thread-types";

export interface ShadowProfileData {
  readonly identity: ShadowProfileIdentity;
  readonly counterpartName: string;
  /** The other person's account; absent on an owner-shadow thread where blocking cannot apply. */
  readonly counterpartUserId: string | null;
  readonly friendshipId: string | null;
  readonly consent: FriendshipConsent | null;
  readonly block: Block | null;
  readonly contactUnavailable: boolean;
  readonly ended: boolean;
  /** The friendship or block read failed, so the contact state is unknown (Screen 8 → Error). */
  readonly failed: boolean;
}

export interface ShadowProfileSheetProps {
  readonly threadId: string;
  readonly data: ShadowProfileData;
  readonly open: boolean;
  readonly onClose: () => void;
}

/** Screen 8 → Shadow profile. */
export function ShadowProfileSheet({
  threadId,
  data,
  open,
  onClose,
}: ShadowProfileSheetProps) {
  const router = useRouter();
  const online = useOnline();
  const [, startTransition] = useTransition();
  const [action, setAction] = useState<ThreadActionDialog | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [unblocking, setUnblocking] = useState(false);
  const [unblockError, setUnblockError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setAction(null);
      setAnnouncement("");
      setUnblockError(null);
    }
  }, [open]);

  const { identity, counterpartName, counterpartUserId, friendshipId, consent, block } = data;
  const automatedLine = fill(
    identity.isOwnerShadow
      ? threadCopy.profile.automatedOwnerShadow
      : threadCopy.profile.automated,
    { shadow: identity.shadowName, owner: identity.ownerName },
  );
  const stateNote = data.ended
    ? threadCopy.profile.endedNote
    : data.contactUnavailable
      ? threadCopy.profile.unavailableNote
      : null;
  const withdrawAvailable =
    !identity.isOwnerShadow &&
    !data.failed &&
    !data.ended &&
    friendshipId !== null &&
    consent !== "none";
  const blockAvailable =
    !identity.isOwnerShadow &&
    !data.failed &&
    !data.ended &&
    !data.contactUnavailable &&
    counterpartUserId !== null;

  function completed(_dialog: ThreadActionDialog, message: string) {
    setAction(null);
    setAnnouncement(message);
    startTransition(() => {
      router.refresh();
    });
  }

  async function unblock(): Promise<void> {
    if (block === null || unblocking) return;
    setUnblocking(true);
    setUnblockError(null);
    const result = await unblockThreadPerson({ threadId, blockId: block.id });
    setUnblocking(false);
    if (!result.ok) {
      setUnblockError(failureMessage(result.failure));
      return;
    }
    setAnnouncement(fill(threadCopy.block.unblocked, { name: counterpartName }));
    startTransition(() => {
      router.refresh();
    });
  }

  return (
    <>
      <Dialog
        open={open}
        onClose={onClose}
        title={identity.shadowName}
        description={automatedLine}
        dismissLabel={threadCopy.profile.close}
      >
        <dl className="grid grid-cols-[auto_1fr] items-baseline gap-x-3 gap-y-1 border-b border-border pb-4">
          <dt className="text-caption text-text-secondary">
            {identity.isOwnerShadow
              ? threadCopy.profile.ownerSelfLabel
              : threadCopy.profile.ownerLabel}
          </dt>
          <dd className="text-body text-text-primary">{identity.ownerName}</dd>
        </dl>

        {stateNote === null ? null : (
          <p className="text-caption text-text-secondary">{stateNote}</p>
        )}

        {identity.isOwnerShadow ? (
          <div className="flex flex-col gap-2">
            <p className="text-caption text-text-secondary">
              {threadCopy.profile.voiceSettingsBody}
            </p>
            <Link
              href="/settings#voice"
              className={cx(buttonClassName("secondary"), "w-full")}
            >
              {threadCopy.profile.voiceSettings}
            </Link>
          </div>
        ) : data.failed ? (
          <Alert
            tone="error"
            title={threadCopy.profile.errorNote}
            action={<RetryButton label={threadCopy.error.retry} />}
          >
            {threadCopy.profile.errorBody}
          </Alert>
        ) : (
          <div
            role="group"
            aria-label={threadCopy.profile.actionsLabel}
            className="flex flex-col gap-2"
          >
            <Button
              variant="secondary"
              className="w-full justify-start"
              disabled={!online}
              onClick={() => setAction("report")}
            >
              {threadCopy.profile.report}
            </Button>

            {blockAvailable ? (
              block === null ? (
                <Button
                  variant="destructive"
                  className="w-full justify-start"
                  disabled={!online}
                  onClick={() => setAction("block")}
                >
                  {fill(threadCopy.profile.block, { name: counterpartName })}
                </Button>
              ) : (
                <Button
                  variant="secondary"
                  className="w-full justify-start"
                  disabled={!online}
                  isPending={unblocking}
                  onClick={() => void unblock()}
                >
                  {fill(threadCopy.profile.unblock, { name: counterpartName })}
                </Button>
              )
            ) : null}

            {withdrawAvailable ? (
              <Button
                variant="ghost"
                className="w-full justify-start"
                disabled={!online}
                onClick={() => setAction("withdraw")}
              >
                {threadCopy.profile.withdraw}
              </Button>
            ) : friendshipId === null && !data.failed && !data.ended ? (
              <Link
                href="/friends"
                className={cx(buttonClassName("ghost"), "w-full justify-start")}
              >
                {threadCopy.withdraw.manageInFriends}
              </Link>
            ) : null}

            {unblockError === null ? null : (
              <p role="alert" className="text-caption text-crimson-500">
                {unblockError}
              </p>
            )}

            {online ? null : (
              <p role="status" className="text-caption text-text-secondary">
                {threadCopy.header.connectToChange}
              </p>
            )}
          </div>
        )}

        {announcement.length > 0 ? (
          <p role="status" aria-live="polite" className="text-caption text-sage-700">
            {announcement}
          </p>
        ) : null}
      </Dialog>

      {identity.isOwnerShadow ? null : (
        <ThreadActionDialogs
          threadId={threadId}
          friendshipId={friendshipId}
          counterpartUserId={counterpartUserId}
          counterpartName={counterpartName}
          open={action}
          onClose={() => setAction(null)}
          onCompleted={completed}
        />
      )}
    </>
  );
}
