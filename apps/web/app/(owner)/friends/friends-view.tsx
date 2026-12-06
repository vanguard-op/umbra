import {
  Alert,
  Badge,
  ButtonLink,
  EmptyState,
  type BadgeTone,
} from "../../../components/primitives";

import { friendsCopy } from "./copy";
import { OfflineNotice, RetryButton } from "../home/notices";

export interface FriendRowView {
  readonly id: string;
  readonly name: string;
  readonly initials: string;
  readonly consent: "none" | "one_time" | "persistent";
  readonly consentLabel: string;
  readonly consentDetail: string;
  readonly connectedLabel: string | null;
}

export interface FriendsViewProps {
  readonly friends: readonly FriendRowView[];
  readonly groups: readonly string[];
  readonly pendingCount: number;
  readonly friendsError: boolean;
  readonly groupsError: boolean;
}

const CONSENT_TONE: Readonly<Record<FriendRowView["consent"], BadgeTone>> = {
  none: "neutral",
  one_time: "accent",
  persistent: "success",
};

/**
 * Screen 9, Friends. The consent state sits beside every friend and carries the strongest weight
 * in the row; the name, the avatar, and the groups stay quieter (Screen 9 → Visual Focus).
 */
export function FriendsView({
  friends,
  groups,
  pendingCount,
  friendsError,
  groupsError,
}: FriendsViewProps) {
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

          <ul className="flex flex-col border-t border-border">
            {friends.map((friend) => (
              <li
                key={friend.id}
                className="flex flex-col gap-3 border-b border-border py-4 phablet:flex-row phablet:items-center phablet:justify-between"
              >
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
                      <p className="text-caption text-text-secondary">{friend.connectedLabel}</p>
                    )}
                  </div>
                </div>

                <div className="flex shrink-0 flex-col gap-1 phablet:items-end">
                  <Badge tone={CONSENT_TONE[friend.consent]}>{friend.consentLabel}</Badge>
                  <p className="max-w-56 text-caption text-text-secondary phablet:text-right">
                    {friend.consentDetail}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {friends.length === 0 ? null : (
        <section aria-labelledby="friends-groups-heading" className="flex flex-col gap-3">
          <div className="flex flex-col gap-1">
            <h2 id="friends-groups-heading" className="text-heading-2 text-text-primary">
              {friendsCopy.groups.heading}
            </h2>
            <p className="text-body text-text-secondary">{friendsCopy.groups.hint}</p>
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
            <p className="text-body text-text-secondary">{friendsCopy.groups.empty}</p>
          ) : (
            <ul className="flex flex-wrap gap-2">
              {groups.map((group) => (
                <li key={group}>
                  <Badge tone="neutral">{group}</Badge>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}
