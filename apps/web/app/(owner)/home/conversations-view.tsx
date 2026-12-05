import Image from "next/image";
import Link from "next/link";

import {
  Alert,
  Button,
  EmptyState,
  Skeleton,
  TextField,
} from "../../../components/primitives";
import buttonStyles from "../../../components/primitives/button.module.css";
import { cx } from "../../../lib/cn";
import type { components } from "../../../lib/api/schema";

import emptyThread from "../../../../../.assets/empty-thread/master.png";

import { ConnectionNotice } from "./connection-notice";
import { conversationsCopy } from "./copy";
import { conversationThreads, formatRelative } from "./format";
import { ThreadRow } from "./thread-row";

type ThreadListItem = components["schemas"]["ThreadListItem"];

export type ConversationsTab = "active" | "waiting" | "closed";

const TABS: readonly ConversationsTab[] = ["active", "waiting", "closed"];

function tabHref(tab: ConversationsTab, query: string): string {
  const params = new URLSearchParams({ tab });
  if (query.length > 0) params.set("q", query);
  return `/threads?${params.toString()}`;
}

function tabStyle(tab: ConversationsTab, activeTab: ConversationsTab): string {
  return cx(
    "block rounded-md px-3 py-2 font-body text-label transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none",
    tab === activeTab
      ? "bg-dusk-100 font-medium text-dusk-900"
      : "text-text-secondary hover:bg-ink-200 hover:text-text-primary",
  );
}

function nextActionLabel(item: ThreadListItem): string {
  if (item.waitingForOwner) return conversationsCopy.rows.status.waiting;
  return conversationsCopy.rows.status[item.thread.status];
}

function rowName(item: ThreadListItem): string {
  return item.counterpart?.displayName ?? conversationsCopy.rows.fallbackName;
}

export interface ConversationsViewProps {
  threads: readonly ThreadListItem[];
  error: boolean;
  query: string;
  tab: ConversationsTab;
  nextCursor: string | null;
  locale?: string;
  now: Date;
}

/**
 * Screen 7: Conversations.
 *
 * The row with the clearest next action owns the first view, so a thread waiting on the owner sorts
 * above the rest and carries the tinted step. Search and filters are URL state and the list itself
 * is rendered on the server; the only client leaves are the row's EVT-009 report and the offline
 * notice.
 */
export function ConversationsView({
  threads,
  error,
  query,
  tab,
  nextCursor,
  locale,
  now,
}: ConversationsViewProps) {
  const ordered = conversationThreads(threads);
  const filtered = query.length > 0 || tab !== "active";
  const nextHref = (() => {
    if (nextCursor === null) return null;
    const params = new URLSearchParams({ tab, cursor: nextCursor });
    if (query.length > 0) params.set("q", query);
    return `/threads?${params.toString()}`;
  })();

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header>
        <h1 className="font-display text-display-2">{conversationsCopy.title}</h1>
        <p className="mt-1 font-body text-body text-text-secondary">
          {conversationsCopy.subtitle}
        </p>
      </header>

      <ConnectionNotice
        title={conversationsCopy.offline.title}
        body={conversationsCopy.offline.body}
      />

      <search>
        <form action="/threads" method="get" className="flex flex-wrap items-end gap-2">
          <TextField
            className="min-w-0 flex-1"
            label={conversationsCopy.searchLabel}
            name="q"
            type="search"
            defaultValue={query}
            placeholder={conversationsCopy.searchPlaceholder}
            autoComplete="off"
          />
          {tab === "active" ? null : <input type="hidden" name="tab" value={tab} />}
          <Button type="submit" variant="secondary">
            {conversationsCopy.searchAction}
          </Button>
        </form>
      </search>

      <nav aria-label={conversationsCopy.filtersLabel}>
        <ul className="flex flex-wrap gap-1">
          {TABS.map((entry) => (
            <li key={entry}>
              <Link
                replace
                href={tabHref(entry, query)}
                aria-current={entry === tab ? "page" : undefined}
                className={tabStyle(entry, tab)}
              >
                {conversationsCopy.tabs[entry]}
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      {error ? (
        <Alert
          tone="danger"
          title={conversationsCopy.errors.title}
          action={
            <Link
              href={`/threads?${new URLSearchParams({
                tab,
                ...(query.length === 0 ? {} : { q: query }),
              }).toString()}`}
              className={cx(buttonStyles.button, buttonStyles.outline)}
            >
              {conversationsCopy.errors.retry}
            </Link>
          }
        >
          {conversationsCopy.errors.body}
        </Alert>
      ) : ordered.length === 0 ? (
        filtered ? (
          <section className="rounded-md border border-border bg-surface-secondary p-6">
            <h2 className="font-display text-heading-2">{conversationsCopy.noMatch.title}</h2>
            <p className="mt-1 font-body text-body text-text-secondary">
              {conversationsCopy.noMatch.body}
            </p>
            <Link
              href="/threads"
              className="mt-3 inline-block rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
            >
              {conversationsCopy.noMatch.action}
            </Link>
          </section>
        ) : (
          <EmptyState
            title={conversationsCopy.empty.title}
            illustration={
              <Image
                src={emptyThread}
                alt={conversationsCopy.empty.illustrationAlt}
                width={1600}
                height={1200}
                className="h-auto w-full max-w-xs"
              />
            }
            action={
              <Link
                href="/friends"
                className={cx(buttonStyles.button, buttonStyles.primary)}
              >
                {conversationsCopy.empty.action}
              </Link>
            }
          >
            {conversationsCopy.empty.body}
          </EmptyState>
        )
      ) : (
        <ul className="flex flex-col gap-3">
          {ordered.map((item) => {
            const name = rowName(item);
            const action = nextActionLabel(item);
            return (
              <ThreadRow
                key={item.thread.id}
                href={`/threads/${encodeURIComponent(item.thread.id)}`}
                kind={item.thread.kind}
                status={item.thread.status}
                name={name}
                preview={item.lastMessage?.body ?? conversationsCopy.rows.noMessage}
                when={formatRelative(
                  item.thread.lastMessageAt,
                  now,
                  locale,
                  conversationsCopy.rows.unknownTime,
                )}
                whenIso={item.thread.lastMessageAt}
                waitingForOwner={item.waitingForOwner}
                nextAction={action}
                openLabel={
                  item.counterpart === undefined
                    ? conversationsCopy.rows.openFallback(action)
                    : conversationsCopy.rows.open(name, action)
                }
              />
            );
          })}
        </ul>
      )}

      {nextHref === null ? null : (
        <div>
          <Link
            href={nextHref}
            className={cx(buttonStyles.button, buttonStyles.outline)}
          >
            {conversationsCopy.nextPage}
          </Link>
        </div>
      )}
    </div>
  );
}

/** Five skeleton rows, the shape Screen 7 declares for its loading state. */
export function ConversationsSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6" aria-busy="true">
      <p role="status" className="sr-only">
        {conversationsCopy.loading}
      </p>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-4 w-72" />
      </div>
      <Skeleton className="h-12 w-full" />
      <div className="flex flex-col gap-3">
        {["one", "two", "three", "four", "five"].map((row) => (
          <div key={row} data-testid="thread-skeleton-row">
            <Skeleton className="h-24 w-full" />
          </div>
        ))}
      </div>
    </div>
  );
}
