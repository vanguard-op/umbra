"use client";

/**
 * Screen 9, Friends (FEAT-003, FEAT-010).
 *
 * The consent state sits beside every friend and carries the strongest weight in the row; the name,
 * the avatar, a voice override, and the groups stay quieter. A friend the viewer blocked swaps the
 * consent badge for a blocked badge and offers Unblock; a friend who blocked the viewer shows the
 * consent-none badge and a contact-unavailable note with no block label (Screen 9 → Friend row
 * states).
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useTransition } from "react";

import {
  Alert,
  Badge,
  Button,
  ButtonLink,
  Dialog,
  EmptyState,
  IconButton,
  type BadgeTone,
} from "../../../components/primitives";
import { focusRing } from "../../../components/primitives/focus";
import { cx } from "../../../lib/cn";
import { useTelemetry } from "../../../lib/telemetry";
import { VOICE_TONE_WORD, type VoiceSettings } from "../../../lib/voice/model";
import { voiceOptionCopy } from "../../../lib/voice/copy";

import {
  blockFriendAction,
  revokeFriendshipAction,
  unblockFriendAction,
} from "./actions";
import type { ActionFailureCode, CreateGroupResult } from "./action-types";
import { ChangeConsentSheet } from "./change-consent-sheet";
import { friendsCopy, requestsCopy, type ConsentChoice } from "./copy";
import { FriendVoiceSheet, type FriendVoiceSaved } from "./friend-voice-sheet";
import { GroupNameDialog } from "./group-name-dialog";
import { OfflineNotice, RetryButton } from "../home/notices";
import { useOnline } from "./use-online";

export interface FriendRowView {
  readonly id: string;
  /** The other person's account; the Block write names this id. */
  readonly userId?: string;
  readonly name: string;
  readonly initials: string;
  readonly consent: ConsentChoice;
  readonly consentLabel: string;
  readonly consentDetail: string;
  readonly connectedLabel: string | null;
  /** The viewer accepted this request, so they granted the consent and may change it (FEAT-003). */
  readonly canChangeConsent: boolean;
  /** The viewer's block of this friend, when one exists (FEAT-010). */
  readonly block?: { readonly id: string; readonly createdAt: string } | null;
  /** The block's calendar date, already formatted for this locale. */
  readonly blockedAtLabel?: string | null;
  /** The friend blocked the viewer: no block label and no Unblock is offered. */
  readonly unavailable?: boolean;
  /** The owner's voice override for this friend, or null when the friend hears the shadow voice. */
  readonly voice?: VoiceSettings | null;
}

export interface GroupSummaryView {
  readonly id: string;
  readonly name: string;
  readonly memberCount: number;
}

export interface FriendsViewProps {
  readonly friends: readonly FriendRowView[];
  /** The owner's shadow voice, which a friend without an override reads (Screen 9 → Inherit). */
  readonly shadowVoice?: VoiceSettings | null;
  readonly groups: readonly GroupSummaryView[];
  readonly pendingCount: number;
  readonly friendsError: boolean;
  readonly groupsError: boolean;
  readonly onCreateGroup: (input: { name: string }) => Promise<CreateGroupResult>;
}

const CONSENT_TONE: Readonly<Record<FriendRowView["consent"], BadgeTone>> = {
  none: "neutral",
  one_time: "accent",
  persistent: "success",
};

function failureCopy(code: ActionFailureCode, fallback: string): string {
  if (code === "offline") return requestsCopy.actionErrors.offline;
  if (code === "session") return requestsCopy.actionErrors.session;
  if (code === "forbidden") return requestsCopy.actionErrors.forbidden;
  return fallback;
}

export function FriendsView({
  friends,
  shadowVoice = null,
  groups,
  pendingCount,
  friendsError,
  groupsError,
  onCreateGroup,
}: FriendsViewProps) {
  const router = useRouter();
  const online = useOnline();
  const telemetry = useTelemetry();
  const [, startTransition] = useTransition();
  const [menuFor, setMenuFor] = useState<string | null>(null);
  const [blockFor, setBlockFor] = useState<FriendRowView | null>(null);
  const [consentFor, setConsentFor] = useState<FriendRowView | null>(null);
  const [voiceFor, setVoiceFor] = useState<FriendRowView | null>(null);
  const [removeFor, setRemoveFor] = useState<FriendRowView | null>(null);
  const [busy, setBusy] = useState(false);
  const [dialogError, setDialogError] = useState<string | null>(null);
  const [removeError, setRemoveError] = useState<string | null>(null);
  const [rowError, setRowError] = useState<{ id: string; message: string } | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [groupSheetOpen, setGroupSheetOpen] = useState(false);
  const listRef = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (menuFor === null) return;
    function onPointer(event: MouseEvent) {
      if (listRef.current !== null && !listRef.current.contains(event.target as Node)) {
        setMenuFor(null);
      }
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setMenuFor(null);
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [menuFor]);

  function refresh() {
    startTransition(() => {
      router.refresh();
    });
  }

  async function confirmBlock(): Promise<void> {
    if (blockFor === null || blockFor.userId === undefined || busy) return;
    setBusy(true);
    setDialogError(null);
    const result = await blockFriendAction({ blockedUserId: blockFor.userId });
    setBusy(false);
    if (!result.ok) {
      setDialogError(failureCopy(result.code, friendsCopy.block.blockError));
      return;
    }
    setAnnouncement(friendsCopy.block.blocked(blockFor.name));
    setBlockFor(null);
    refresh();
  }

  async function confirmRemove(): Promise<void> {
    if (removeFor === null || busy) return;
    setBusy(true);
    setRemoveError(null);
    const result = await revokeFriendshipAction({ friendshipId: removeFor.id });
    setBusy(false);
    if (!result.ok) {
      setRemoveError(failureCopy(result.code, friendsCopy.remove.error));
      return;
    }
    // EVT-037: a friendship becomes revoked. Nothing about the other person leaves this client.
    telemetry.dispatch("friendship_revoked", {});
    setAnnouncement(friendsCopy.remove.done(removeFor.name));
    setRemoveFor(null);
    refresh();
  }

  function voiceSaved(friend: FriendRowView, result: FriendVoiceSaved): void {
    // EVT-038: an owner saved a friendship voice, or removed it and returned to the shadow voice.
    telemetry.dispatch("voice_updated", { scope: "friendship", tone: result.voice.tone });
    setVoiceFor(null);
    setAnnouncement(
      result.removed
        ? friendsCopy.voice.removed(friend.name)
        : friendsCopy.voice.saved(friend.name, VOICE_TONE_WORD[result.voice.tone]),
    );
    refresh();
  }

  function consentSaved(choice: ConsentChoice): void {
    setConsentFor(null);
    setAnnouncement(
      choice === "none"
        ? friendsCopy.consentSheet.savedNone
        : friendsCopy.consentSheet.saved,
    );
    refresh();
  }

  async function unblock(friend: FriendRowView): Promise<void> {
    if (friend.block === undefined || friend.block === null || busy) return;
    setBusy(true);
    setRowError(null);
    const result = await unblockFriendAction({ blockId: friend.block.id });
    setBusy(false);
    if (!result.ok) {
      setRowError({
        id: friend.id,
        message: failureCopy(result.code, friendsCopy.block.unblockError),
      });
      return;
    }
    setAnnouncement(friendsCopy.block.unblocked(friend.name));
    refresh();
  }

  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-4 desktop:flex-row desktop:items-end desktop:justify-between">
        <div className="flex flex-col gap-2">
          <h1 className="text-display-2 text-text-primary">{friendsCopy.title}</h1>
          <p className="text-body text-text-secondary">{friendsCopy.subtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <ButtonLink variant="secondary" href="/friends/requests">
            {pendingCount > 0
              ? friendsCopy.requests.actionCount(pendingCount)
              : friendsCopy.requests.action}
            {pendingCount > 0 ? (
              <Badge tone="accent">{pendingCount}</Badge>
            ) : null}
          </ButtonLink>
          <ButtonLink href="/friends/invite">{friendsCopy.invite}</ButtonLink>
        </div>
      </header>

      <OfflineNotice title={friendsCopy.offline.title} body={friendsCopy.offline.body} />

      {announcement.length > 0 ? (
        <p role="status" aria-live="polite" className="text-caption text-sage-700">
          {announcement}
        </p>
      ) : null}

      {friendsError ? (
        <Alert
          tone="error"
          title={friendsCopy.errors.friendsTitle}
          action={<RetryButton label={friendsCopy.errors.retry} />}
        >
          {friendsCopy.errors.body}
        </Alert>
      ) : friends.length === 0 ? (
        <EmptyState
          title={friendsCopy.empty.title}
          body={friendsCopy.empty.body}
          headingLevel={2}
          illustration={
            // The declared Empty friend asset; the headline repeats its meaning for a reader.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src="/empty-friend.svg"
              alt={friendsCopy.empty.illustrationAlt}
              className="w-full max-w-md"
              width={480}
              height={360}
            />
          }
          action={<ButtonLink href="/friends/invite">{friendsCopy.empty.action}</ButtonLink>}
        />
      ) : (
        <section aria-labelledby="friends-list-heading" className="flex flex-col gap-2">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="friends-list-heading" className="text-heading-2 text-text-primary">
              {friendsCopy.listHeading}
            </h2>
            <p className="font-mono text-caption text-text-secondary">
              {friendsCopy.count(friends.length)}
            </p>
          </div>

          <ul ref={listRef} className="flex flex-col border-t border-border">
            {friends.map((friend) => {
              const blocked = friend.block !== undefined && friend.block !== null;
              const unavailable = friend.unavailable === true && !blocked;
              return (
                <li
                  key={friend.id}
                  className="flex flex-col gap-3 border-b border-border py-4"
                >
                  <div className="flex flex-col gap-3 phablet:flex-row phablet:items-center phablet:justify-between">
                    <div className="flex min-w-0 items-center gap-3">
                      <span
                        aria-hidden="true"
                        className="flex size-button-height shrink-0 items-center justify-center rounded-full bg-dusk-100 font-mono text-caption text-dusk-700"
                      >
                        {friend.initials}
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-label text-text-primary">{friend.name}</p>
                        {friend.connectedLabel === null ? null : (
                          <p className="text-caption text-text-secondary">
                            {friend.connectedLabel}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex shrink-0 flex-col gap-1 phablet:items-end">
                      {blocked ? (
                        <Badge tone="danger">{friendsCopy.block.blockedBadge}</Badge>
                      ) : (
                        <div className="flex flex-wrap gap-1 phablet:justify-end">
                          <Badge tone={CONSENT_TONE[friend.consent]}>
                            {friend.consentLabel}
                          </Badge>
                          {/* The voice badge names the preset only when it differs from the
                              shadow voice, so a friend without an override says nothing (Screen 9). */}
                          {friend.voice === undefined || friend.voice === null ? null : (
                            <Badge tone="neutral">{voiceOptionCopy.presetLabel[friend.voice.tone]}</Badge>
                          )}
                        </div>
                      )}
                      <p className="max-w-56 text-caption text-text-secondary phablet:text-right">
                        {blocked
                          ? (friend.blockedAtLabel ?? friend.consentDetail)
                          : unavailable
                            ? friendsCopy.block.unavailableNote
                            : friend.consentDetail}
                      </p>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      {blocked ? (
                        <Button
                          variant="secondary"
                          disabled={!online || busy}
                          onClick={() => void unblock(friend)}
                        >
                          {friendsCopy.block.unblock}
                        </Button>
                      ) : null}
                      {unavailable ? null : (
                        <div className="relative">
                          <IconButton
                            icon="menu"
                            label={friendsCopy.block.menuLabel(friend.name)}
                            aria-haspopup="menu"
                            aria-expanded={menuFor === friend.id}
                            onClick={() =>
                              setMenuFor((current) =>
                                current === friend.id ? null : friend.id,
                              )
                            }
                          />
                          {menuFor === friend.id ? (
                            <div
                              role="menu"
                              aria-label={friendsCopy.block.menuLabel(friend.name)}
                              className="absolute top-full right-0 z-10 mt-2 flex w-56 flex-col gap-1 rounded-md border border-border bg-surface p-2 shadow-2"
                            >
                              {friend.canChangeConsent && !blocked ? (
                                <Button
                                  role="menuitem"
                                  variant="ghost"
                                  className="w-full justify-start"
                                  disabled={!online}
                                  onClick={() => {
                                    setMenuFor(null);
                                    setConsentFor(friend);
                                  }}
                                >
                                  {friendsCopy.consentSheet.menu}
                                </Button>
                              ) : null}

                              {/* The voice this friend hears opens only for a friend the viewer
                                  can still reach, and only when the shadow voice loaded, because
                                  an override starts from it; a blocked friend offers Unblock alone. */}
                              {blocked || shadowVoice === null ? null : (
                                <Button
                                  role="menuitem"
                                  variant="ghost"
                                  className="w-full justify-start"
                                  disabled={!online}
                                  onClick={() => {
                                    setMenuFor(null);
                                    setVoiceFor(friend);
                                  }}
                                >
                                  {friendsCopy.voice.menu}
                                </Button>
                              )}

                              <Button
                                role="menuitem"
                                variant="ghost"
                                className="w-full justify-start"
                                disabled={!online}
                                onClick={() => {
                                  setMenuFor(null);
                                  if (blocked) {
                                    void unblock(friend);
                                  } else {
                                    setDialogError(null);
                                    setBlockFor(friend);
                                  }
                                }}
                              >
                                {blocked ? friendsCopy.block.unblock : friendsCopy.block.block}
                              </Button>

                              {/* A blocked friend offers Unblock only; removal appears once unblocked. */}
                              {blocked ? null : (
                                <Button
                                  role="menuitem"
                                  variant="ghost"
                                  className="w-full justify-start"
                                  disabled={!online}
                                  onClick={() => {
                                    setMenuFor(null);
                                    setRemoveError(null);
                                    setRemoveFor(friend);
                                  }}
                                >
                                  {friendsCopy.remove.menu}
                                </Button>
                              )}
                            </div>
                          ) : null}
                        </div>
                      )}
                    </div>
                  </div>

                  {rowError?.id === friend.id ? (
                    <p role="alert" className="text-caption text-crimson-700">
                      {rowError.message}
                    </p>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <section aria-labelledby="friends-groups-heading" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-col gap-1">
            <h2 id="friends-groups-heading" className="text-heading-2 text-text-primary">
              {friendsCopy.groups.heading}
            </h2>
            <p className="text-body text-text-secondary">{friendsCopy.groups.hint}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <ButtonLink href="/friends/groups" variant="ghost">
              {friendsCopy.groups.manage}
            </ButtonLink>
            <Button
              variant="secondary"
              disabled={!online}
              onClick={() => setGroupSheetOpen(true)}
            >
              {friendsCopy.groups.create}
            </Button>
          </div>
        </div>

        {groupsError ? (
          <Alert
            tone="error"
            title={friendsCopy.errors.groupsTitle}
            action={<RetryButton label={friendsCopy.errors.retry} />}
          >
            {friendsCopy.errors.body}
          </Alert>
        ) : groups.length === 0 ? (
          <div className="flex flex-col gap-3 rounded-lg border border-border bg-surface-secondary p-5">
            <p className="text-body text-text-secondary">{friendsCopy.groups.empty}</p>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                disabled={!online}
                onClick={() => setGroupSheetOpen(true)}
              >
                {friendsCopy.groups.create}
              </Button>
              <ButtonLink href="/friends/groups" variant="ghost">
                {friendsCopy.groups.manage}
              </ButtonLink>
            </div>
          </div>
        ) : (
          <ul className="flex flex-col border-t border-border">
            {groups.map((group) => (
              <li key={group.id}>
                <Link
                  href={`/friends/groups/${group.id}`}
                  className={`flex min-h-button-height items-center justify-between gap-4 border-b border-border py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary ${focusRing}`}
                  aria-label={`${friendsCopy.groups.open(group.name)} · ${friendsCopy.groups.count(group.memberCount)}`}
                >
                  <span className="min-w-0 truncate text-label text-text-primary">
                    {group.name}
                  </span>
                  <Badge tone={group.memberCount === 0 ? "neutral" : "accent"}>
                    {friendsCopy.groups.count(group.memberCount)}
                  </Badge>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <GroupNameDialog
        open={groupSheetOpen}
        onClose={() => setGroupSheetOpen(false)}
        existing={groups}
        onCreate={onCreateGroup}
        online={online}
        onCreated={(group) => {
          setGroupSheetOpen(false);
          router.push(`/friends/groups/${group.id}`);
        }}
      />

      <Dialog
        open={blockFor !== null}
        onClose={() => {
          if (!busy) setBlockFor(null);
        }}
        title={friendsCopy.block.dialogTitle(blockFor?.name ?? "")}
        description={friendsCopy.block.dialogBody}
        dismissLabel={friendsCopy.block.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={() => setBlockFor(null)} disabled={busy}>
              {friendsCopy.block.cancel}
            </Button>
            <Button variant="destructive" onClick={() => void confirmBlock()} isPending={busy}>
              {friendsCopy.block.confirm}
            </Button>
          </>
        }
      >
        {dialogError === null ? null : <Alert tone="error">{dialogError}</Alert>}
      </Dialog>

      <Dialog
        open={removeFor !== null}
        onClose={() => {
          if (!busy) setRemoveFor(null);
        }}
        title={friendsCopy.remove.title(removeFor?.name ?? "")}
        description={friendsCopy.remove.body}
        dismissLabel={friendsCopy.remove.cancel}
        footer={
          <>
            <Button variant="ghost" onClick={() => setRemoveFor(null)} disabled={busy}>
              {friendsCopy.remove.cancel}
            </Button>
            <Button variant="destructive" onClick={() => void confirmRemove()} isPending={busy}>
              {friendsCopy.remove.confirm}
            </Button>
          </>
        }
      >
        {removeError === null ? null : <Alert tone="error">{removeError}</Alert>}
      </Dialog>

      {voiceFor === null || shadowVoice === null ? null : (
        <FriendVoiceSheet
          key={voiceFor.id}
          friendshipId={voiceFor.id}
          name={voiceFor.name}
          initial={voiceFor.voice ?? null}
          shadowVoice={shadowVoice}
          open
          onClose={() => setVoiceFor(null)}
          onSaved={(result) => voiceSaved(voiceFor, result)}
        />
      )}

      {consentFor === null ? null : (
        <ChangeConsentSheet
          key={consentFor.id}
          friendshipId={consentFor.id}
          name={consentFor.name}
          current={consentFor.consent}
          open
          onClose={() => setConsentFor(null)}
          onSaved={consentSaved}
        />
      )}
    </div>
  );
}
