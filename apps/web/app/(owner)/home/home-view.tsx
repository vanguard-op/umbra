import Link from "next/link";

import { Alert, EmptyState, Skeleton, SkeletonText } from "../../../components/primitives";
import buttonStyles from "../../../components/primitives/button.module.css";
import { cx } from "../../../lib/cn";
import type { components } from "../../../lib/api/schema";

import { ConnectionNotice } from "./connection-notice";
import { homeCopy } from "./copy";
import { formatRelative, pendingApprovals, recentThreads } from "./format";
import { ThreadRow, TrackedThreadLink } from "./thread-row";

type ApprovalListItem = components["schemas"]["ApprovalListItem"];
type ThreadListItem = components["schemas"]["ThreadListItem"];

export interface HomeViewProps {
  displayName?: string;
  locale?: string;
  approvals: readonly ApprovalListItem[];
  /** All readable threads; Home lists the active ones and resolves the decision card's thread kind. */
  threads: readonly ThreadListItem[];
  approvalsError: boolean;
  threadsError: boolean;
  now: Date;
  /** The retry target for a failed section; the coordinating page supplies the current path. */
  retryHref?: string;
}

function nextActionLabel(item: ThreadListItem): string {
  if (item.waitingForOwner) return homeCopy.rows.status.waiting;
  return homeCopy.rows.status[item.thread.status];
}

function rowName(item: ThreadListItem): string {
  return item.counterpart?.displayName ?? homeCopy.rows.fallbackName;
}

/**
 * Screen 6: Home.
 *
 * The single card that needs a decision owns the first view. Active threads stay quiet beneath it.
 * The header keeps the invitation action quiet until the empty state makes it the one next step.
 * The digest card is FEAT-012 and arrives with its phase.
 */
export function HomeView({
  displayName,
  locale,
  approvals,
  threads,
  approvalsError,
  threadsError,
  now,
  retryHref = "/home",
}: HomeViewProps) {
  const pending = pendingApprovals(approvals, now);
  const first = pending[0];
  const recent = recentThreads(
    threads.filter((item) => item.thread.status === "active"),
    now,
  ).slice(0, 5);
  const firstThread =
    first === undefined
      ? undefined
      : threads.find((item) => item.thread.id === first.action.threadId);
  const isEmpty = !approvalsError && !threadsError && pending.length === 0 && recent.length === 0;

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-display-2">{homeCopy.greeting(displayName)}</h1>
          <p className="mt-1 font-body text-body text-text-secondary">{homeCopy.subtitle}</p>
        </div>
        {isEmpty ? null : (
          <Link
            href="/friends/invite"
            className={cx(buttonStyles.button, buttonStyles.secondary)}
          >
            {homeCopy.invite}
          </Link>
        )}
      </header>

      <ConnectionNotice title={homeCopy.offline.title} body={homeCopy.offline.body} />

      {isEmpty ? (
        <EmptyState
          title={homeCopy.empty.title}
          action={
            <Link
              href="/friends/invite"
              className={cx(buttonStyles.button, buttonStyles.primary)}
            >
              {homeCopy.empty.action}
            </Link>
          }
        >
          {homeCopy.empty.body}
        </EmptyState>
      ) : (
        <div className="flex flex-col gap-6">
          {approvalsError ? (
            <Alert
              tone="danger"
              title={homeCopy.errors.approvalsTitle}
              action={
                <Link
                  href={retryHref}
                  className={cx(buttonStyles.button, buttonStyles.outline)}
                >
                  {homeCopy.errors.retry}
                </Link>
              }
            >
              {homeCopy.errors.body}
            </Alert>
          ) : first === undefined ? null : (
            <section
              aria-label={homeCopy.decision.label}
              className="rounded-md border border-dusk-300 bg-dusk-100 p-6 shadow-2"
            >
              <p className="font-body text-label font-medium text-dusk-700">
                {homeCopy.decision.label}
              </p>
              <h2 className="mt-2 font-display text-heading-1 text-text-primary">
                {first.action.description}
              </h2>
              <p className="mt-2 font-body text-body text-text-secondary">
                {homeCopy.decision.detail}
              </p>
              <p className="mt-1 font-body text-caption text-text-secondary">
                {homeCopy.decision.expires(
                  formatRelative(first.approval.expiresAt, now, locale),
                )}
              </p>
              <div className="mt-4">
                <TrackedThreadLink
                  href={`/threads/${encodeURIComponent(first.action.threadId)}`}
                  kind={firstThread?.thread.kind}
                  className={cx(buttonStyles.button, buttonStyles.primary)}
                >
                  {homeCopy.decision.review(pending.length)}
                </TrackedThreadLink>
              </div>
            </section>
          )}

          <section aria-labelledby="home-threads-heading" className="flex flex-col gap-3">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="home-threads-heading" className="font-display text-heading-2">
                {homeCopy.threads.heading}
              </h2>
              <Link
                href="/threads"
                className="rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
              >
                {homeCopy.threads.all}
              </Link>
            </div>

            {threadsError ? (
              <Alert
                tone="danger"
                title={homeCopy.errors.threadsTitle}
                action={
                  <Link
                    href={retryHref}
                    className={cx(buttonStyles.button, buttonStyles.outline)}
                  >
                    {homeCopy.errors.retry}
                  </Link>
                }
              >
                {homeCopy.errors.body}
              </Alert>
            ) : recent.length === 0 ? (
              <div className="rounded-md border border-border bg-surface-secondary p-4">
                <p className="font-body text-body text-text-secondary">{homeCopy.threads.empty}</p>
                <Link
                  href="/friends"
                  className="mt-2 inline-block rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
                >
                  {homeCopy.threads.friends}
                </Link>
              </div>
            ) : (
              <ul className="flex flex-col gap-3">
                {recent.map((item) => {
                  const name = rowName(item);
                  const action = nextActionLabel(item);
                  return (
                    <ThreadRow
                      key={item.thread.id}
                      href={`/threads/${encodeURIComponent(item.thread.id)}`}
                      kind={item.thread.kind}
                      status={item.thread.status}
                      name={name}
                      preview={item.lastMessage?.body ?? homeCopy.rows.noMessage}
                      when={formatRelative(
                        item.thread.lastMessageAt,
                        now,
                        locale,
                        homeCopy.rows.unknownTime,
                      )}
                      whenIso={item.thread.lastMessageAt}
                      waitingForOwner={item.waitingForOwner}
                      nextAction={action}
                      openLabel={
                        item.counterpart === undefined
                          ? homeCopy.rows.openFallback(action)
                          : homeCopy.rows.open(name, action)
                      }
                      compact
                    />
                  );
                })}
              </ul>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

/** Loading skeleton in the shape of the composed screen; the live region announces the wait. */
export function HomeSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p role="status" className="sr-only">
        {homeCopy.loading}
      </p>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-col gap-2">
          <Skeleton className="h-10 w-64" />
          <Skeleton className="h-4 w-56" />
        </div>
        <Skeleton className="h-12 w-32" />
      </div>
      <Skeleton className="h-40 w-full" />
      <div className="flex flex-col gap-3">
        <Skeleton className="h-7 w-40" />
        <SkeletonText lines={2} />
        <SkeletonText lines={2} />
        <SkeletonText lines={2} />
      </div>
    </div>
  );
}
