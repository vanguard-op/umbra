import Link from "next/link";

import { Alert, Badge, Card, EmptyState, Skeleton } from "../../../../components/primitives";
import buttonStyles from "../../../../components/primitives/button.module.css";
import { cx } from "../../../../lib/cn";
import type { components } from "../../../../lib/api/schema";

import { requestsCopy } from "../copy";
import { OfflineNotice } from "../offline-notice";

import type { InviteOutcome } from "./requests-screen";
import { RequestCard } from "./request-card";

type FriendshipListItem = components["schemas"]["FriendshipListItem"];

export interface RequestsViewProps {
  /** The signed-in owner's id; an empty value only occurs with `error` set. */
  currentUserId: string;
  pending: readonly FriendshipListItem[];
  error: boolean;
  inviteOutcome: InviteOutcome;
}

function isIncoming(item: FriendshipListItem, currentUserId: string): boolean {
  return item.friendship.addresseeId === currentUserId;
}

/**
 * Screen 10: Friend Requests.
 *
 * The decision card owns the first view: the consent choice starts on one-time consent and the two
 * actions sit directly under it. An outgoing request stays visible but quiet, so the owner can tell
 * waiting from needing a decision. The `invite` outcome confirms what happened after the public
 * consent route resolved a link.
 */
export function RequestsView({
  currentUserId,
  pending,
  error,
  inviteOutcome,
}: RequestsViewProps) {
  const incoming = pending.filter((item) => isIncoming(item, currentUserId));
  const outgoing = pending.filter((item) => !isIncoming(item, currentUserId));
  const ordered = [...incoming, ...outgoing];
  const empty = !error && inviteOutcome === null && ordered.length === 0;

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-display-2">{requestsCopy.title}</h1>
          <p className="mt-1 font-body text-body text-text-secondary">{requestsCopy.subtitle}</p>
        </div>
        <Link
          href="/friends"
          className="rounded-sm px-1 font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
        >
          {requestsCopy.back}
        </Link>
      </header>

      <OfflineNotice title={requestsCopy.offline.title} body={requestsCopy.offline.body} />

      {inviteOutcome === null ? null : (
        <Alert
          tone={inviteOutcome === "resolved" ? "success" : "info"}
          title={
            inviteOutcome === "resolved"
              ? requestsCopy.resolved.title
              : requestsCopy.closed.title
          }
          action={
            <Link
              href="/friends"
              className={cx(buttonStyles.button, buttonStyles.outline)}
            >
              {inviteOutcome === "resolved"
                ? requestsCopy.resolved.action
                : requestsCopy.closed.action}
            </Link>
          }
        >
          {inviteOutcome === "resolved" ? requestsCopy.resolved.body : requestsCopy.closed.body}
        </Alert>
      )}

      {error ? (
        <Alert
          tone="danger"
          title={requestsCopy.errors.title}
          action={
            <Link
              href="/friends/requests"
              className={cx(buttonStyles.button, buttonStyles.outline)}
            >
              {requestsCopy.errors.retry}
            </Link>
          }
        >
          {requestsCopy.errors.body}
        </Alert>
      ) : empty ? (
        <EmptyState
          title={requestsCopy.empty.title}
          action={
            <Link
              href="/friends"
              className={cx(buttonStyles.button, buttonStyles.secondary)}
            >
              {requestsCopy.empty.action}
            </Link>
          }
        >
          {requestsCopy.empty.body}
        </EmptyState>
      ) : (
        <ul className="flex flex-col gap-3">
          {incoming.map((item) => (
            <RequestCard key={item.friendship.id} item={item} />
          ))}
          {outgoing.map((item) => (
            <li key={item.friendship.id}>
              <Card className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="font-display text-heading-2">
                    {requestsCopy.outgoing(item.counterpart.displayName)}
                  </h3>
                  <p className="mt-1 font-body text-body text-text-secondary">
                    {requestsCopy.outgoingBody}
                  </p>
                </div>
                <Badge>{requestsCopy.outgoingBadge}</Badge>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** A skeleton request card, the shape Screen 10 declares for Loading. */
export function RequestsSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p role="status" className="sr-only">
        {requestsCopy.loading}
      </p>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-56" />
        <Skeleton className="h-4 w-80" />
      </div>
      <div
        className="flex flex-col gap-4 rounded-md border border-border bg-surface-secondary p-4"
        data-testid="request-skeleton"
      >
        <Skeleton className="h-6 w-48" />
        <Skeleton className="h-4 w-full" />
        <div className="flex flex-col gap-2">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
        <div className="flex gap-2">
          <Skeleton className="h-11 w-44" />
          <Skeleton className="h-11 w-24" />
        </div>
      </div>
    </div>
  );
}
