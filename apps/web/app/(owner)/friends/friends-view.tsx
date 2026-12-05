import Image from "next/image";
import Link from "next/link";

import { Alert, Badge, Card, EmptyState, Skeleton } from "../../../components/primitives";
import type { BadgeTone } from "../../../components/primitives";
import buttonStyles from "../../../components/primitives/button.module.css";
import { cx } from "../../../lib/cn";
import type { components } from "../../../lib/api/schema";

import emptyContact from "../../../../../.assets/empty-contact/master.png";

import { friendsCopy } from "./copy";
import { initials } from "./format";
import { OfflineNotice } from "./offline-notice";

type FriendshipListItem = components["schemas"]["FriendshipListItem"];
type FriendGroup = components["schemas"]["FriendGroup"];
type ShadowConsent = components["schemas"]["shadowConsent"];

const CONSENT_TONE: Readonly<Record<ShadowConsent, BadgeTone>> = {
  none: "warning",
  one_time: "accent",
  persistent: "success",
};

export interface FriendsViewProps {
  accepted: readonly FriendshipListItem[];
  groups: readonly FriendGroup[];
  pendingCount: number;
  friendsError: boolean;
  groupsError: boolean;
}

function FriendRow({ item }: { item: FriendshipListItem }) {
  const name = item.counterpart.displayName;
  const consent = item.friendship.shadowConsent;

  return (
    <li>
      <Card className="flex items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <span
            aria-hidden="true"
            className="flex size-10 shrink-0 items-center justify-center rounded-full bg-dusk-100 font-body text-label font-medium text-dusk-700"
          >
            {initials(name)}
          </span>
          <p className="min-w-0 truncate font-body text-body font-medium text-text-primary">
            {name}
          </p>
        </div>
        <Badge tone={CONSENT_TONE[consent]}>{friendsCopy.consent[consent]}</Badge>
      </Card>
    </li>
  );
}

/**
 * Screen 9: Friends.
 *
 * The consent state beside each friend owns the first view: the row is quiet and the scope badge is
 * the one saturated element. Groups stay below the list as a secondary surface. The empty state
 * makes the invite action the single next step.
 */
export function FriendsView({
  accepted,
  groups,
  pendingCount,
  friendsError,
  groupsError,
}: FriendsViewProps) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-display-2">{friendsCopy.title}</h1>
          <p className="mt-1 font-body text-body text-text-secondary">{friendsCopy.subtitle}</p>
        </div>
        <Link
          href="/friends/invite"
          className={cx(buttonStyles.button, buttonStyles.secondary)}
        >
          {friendsCopy.invite}
        </Link>
      </header>

      <OfflineNotice title={friendsCopy.offline.title} body={friendsCopy.offline.body} />

      <Link
        href="/friends/requests"
        className="flex items-center justify-between gap-3 rounded-md border border-border bg-surface-secondary px-4 py-3 text-text-primary transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
      >
        <span className="flex flex-col">
          <span className="font-body text-label font-medium">
            {friendsCopy.requests.label}
          </span>
          <span className="font-body text-caption text-text-secondary">
            {pendingCount === 0
              ? friendsCopy.requests.none
              : friendsCopy.requests.pending(pendingCount)}
          </span>
        </span>
        <span className="font-body text-label text-dusk-700">
          {friendsCopy.requests.action}
        </span>
      </Link>

      {friendsError ? (
        <Alert
          tone="danger"
          title={friendsCopy.errors.friendsTitle}
          action={
            <Link
              href="/friends"
              className={cx(buttonStyles.button, buttonStyles.outline)}
            >
              {friendsCopy.errors.retry}
            </Link>
          }
        >
          {friendsCopy.errors.body}
        </Alert>
      ) : accepted.length === 0 ? (
        <EmptyState
          title={friendsCopy.empty.title}
          illustration={
            <Image
              src={emptyContact}
              alt={friendsCopy.empty.illustrationAlt}
              width={1600}
              height={1200}
              className="h-auto w-full max-w-xs"
            />
          }
          action={
            <Link
              href="/friends/invite"
              className={cx(buttonStyles.button, buttonStyles.primary)}
            >
              {friendsCopy.empty.action}
            </Link>
          }
        >
          {friendsCopy.empty.body}
        </EmptyState>
      ) : (
        <section aria-labelledby="friends-list-heading" className="flex flex-col gap-3">
          <div className="flex items-baseline justify-between gap-3">
            <h2 id="friends-list-heading" className="font-display text-heading-1">
              {friendsCopy.listHeading}
            </h2>
            <p className="font-body text-caption text-text-secondary">
              {friendsCopy.count(accepted.length)}
            </p>
          </div>
          <ul className="flex flex-col gap-3">
            {accepted.map((item) => (
              <FriendRow key={item.friendship.id} item={item} />
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="friend-groups-heading" className="flex flex-col gap-3">
        <div>
          <h2 id="friend-groups-heading" className="font-display text-heading-1">
            {friendsCopy.groups.heading}
          </h2>
          <p className="mt-1 font-body text-caption text-text-secondary">
            {friendsCopy.groups.hint}
          </p>
        </div>
        {groupsError ? (
          <Alert
            tone="danger"
            title={friendsCopy.errors.groupsTitle}
            action={
              <Link
                href="/friends"
                className={cx(buttonStyles.button, buttonStyles.outline)}
              >
                {friendsCopy.errors.retry}
              </Link>
            }
          >
            {friendsCopy.errors.body}
          </Alert>
        ) : groups.length === 0 ? (
          <p className="font-body text-body text-text-secondary">{friendsCopy.groups.empty}</p>
        ) : (
          <Card>
            <ul className="flex flex-wrap gap-2">
              {groups.map((group) => (
                <li key={group.id}>
                  <Badge tone="accent">{group.name}</Badge>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </section>
    </div>
  );
}

/** Skeleton rows with badge placeholders, the shape Screen 9 declares for Loading. */
export function FriendsSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p role="status" className="sr-only">
        {friendsCopy.loading}
      </p>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-4 w-72" />
      </div>
      <Skeleton className="h-16 w-full" />
      <div className="flex flex-col gap-3">
        {["one", "two", "three"].map((row) => (
          <div
            key={row}
            className="flex items-center justify-between gap-4 rounded-md border border-border bg-surface-secondary p-4"
            data-testid="friend-skeleton-row"
          >
            <div className="flex items-center gap-3">
              <Skeleton className="size-10 rounded-full" />
              <Skeleton className="h-4 w-32" />
            </div>
            <Skeleton className="h-6 w-24" />
          </div>
        ))}
      </div>
    </div>
  );
}
