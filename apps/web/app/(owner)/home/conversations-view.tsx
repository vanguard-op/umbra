"use client";

/**
 * Screen 7, Conversations. The pinned conversation with the owner's shadow leads the list and
 * names what waits on the owner; the friend threads it opened follow under With friends
 * (Screen 7 → Visual Focus, Flow 12). There is no thread-type picker: the + action and the pinned
 * row both open the shadow conversation at its intent composer.
 */
import Link from "next/link";
import { useMemo, useState } from "react";

import {
  Alert,
  Button,
  ButtonLink,
  EmptyState,
  Icon,
  Input,
  buttonClassName,
} from "../../../components/primitives";

import { conversationsCopy } from "./copy";
import { OfflineNotice, RetryButton } from "./notices";
import { ShadowRow, type ShadowRowView } from "./shadow-row";
import { TalkToShadowForm, type TalkToShadowState } from "./talk-to-shadow";
import { ThreadRow, type ThreadRowData } from "./thread-row";

type Filter = "active" | "waiting" | "closed";

const FILTERS: readonly Filter[] = ["active", "waiting", "closed"];

const FILTER_LABELS: Readonly<Record<Filter, string>> = {
  active: conversationsCopy.tabs.active,
  waiting: conversationsCopy.tabs.waiting,
  closed: conversationsCopy.tabs.closed,
};

export interface ConversationsViewProps {
  /** Friend threads only; the pinned shadow row is its own entry. */
  readonly rows: readonly ThreadRowData[];
  readonly shadow: ShadowRowView;
  readonly onTalkToShadow: (state: TalkToShadowState) => Promise<TalkToShadowState>;
  readonly loadError: boolean;
}

function matchesFilter(row: ThreadRowData, filter: Filter): boolean {
  if (filter === "waiting") return row.waiting;
  if (filter === "closed") return row.status === "closed";
  return row.status !== "closed";
}

function matchesSearch(row: ThreadRowData, query: string): boolean {
  if (query.length === 0) return true;
  const needle = query.toLocaleLowerCase();
  return (
    row.name.toLocaleLowerCase().includes(needle) ||
    row.preview.toLocaleLowerCase().includes(needle)
  );
}

function TalkAction({
  shadow,
  onTalkToShadow,
  variant,
}: {
  readonly shadow: ShadowRowView;
  readonly onTalkToShadow: (state: TalkToShadowState) => Promise<TalkToShadowState>;
  readonly variant?: "primary" | "outline";
}) {
  if (shadow.href !== null) {
    return (
      <ButtonLink href={shadow.href} variant={variant ?? "primary"}>
        {conversationsCopy.talkTo(shadow.shadowName)}
      </ButtonLink>
    );
  }
  return (
    <TalkToShadowForm
      label={conversationsCopy.talkTo(shadow.shadowName)}
      action={onTalkToShadow}
      {...(variant === undefined ? {} : { variant })}
    />
  );
}

/** The + action in the app bar; it opens or starts the same one conversation (Screen 7). */
function ShadowPlusAction({
  shadow,
  onTalkToShadow,
}: {
  readonly shadow: ShadowRowView;
  readonly onTalkToShadow: (state: TalkToShadowState) => Promise<TalkToShadowState>;
}) {
  const label = conversationsCopy.talkTo(shadow.shadowName);
  if (shadow.href !== null) {
    return (
      <Link
        href={shadow.href}
        aria-label={label}
        title={label}
        className={buttonClassName("secondary", "size-button-height shrink-0 px-0")}
      >
        <Icon name="plus" size="md" />
      </Link>
    );
  }
  return (
    <TalkToShadowForm
      label={label}
      action={onTalkToShadow}
      variant="secondary"
      className="size-button-height shrink-0 px-0"
    />
  );
}

export function ConversationsView({
  rows,
  shadow,
  onTalkToShadow,
  loadError,
}: ConversationsViewProps) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("active");

  const filtered = useMemo(
    () =>
      rows.filter(
        (row) => matchesFilter(row, filter) && matchesSearch(row, query.trim()),
      ),
    [rows, filter, query],
  );

  const filtering = query.trim().length > 0 || filter !== "active";
  const fullEmpty = rows.length === 0 && shadow.href === null;

  if (loadError) {
    return (
      <div className="flex flex-col gap-6">
        <header className="flex flex-col gap-2">
          <h1 className="text-display-2 text-text-primary">{conversationsCopy.title}</h1>
          <p className="text-body text-text-secondary">{conversationsCopy.subtitle}</p>
        </header>
        <Alert
          tone="error"
          title={conversationsCopy.errors.title}
          action={<RetryButton label={conversationsCopy.errors.retry} />}
        >
          {conversationsCopy.errors.body}
        </Alert>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <header className="flex items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <h1 className="text-display-2 text-text-primary">{conversationsCopy.title}</h1>
          <p className="text-body text-text-secondary">{conversationsCopy.subtitle}</p>
        </div>
        {fullEmpty ? null : (
          <ShadowPlusAction shadow={shadow} onTalkToShadow={onTalkToShadow} />
        )}
      </header>

      <OfflineNotice
        title={conversationsCopy.offline.title}
        body={conversationsCopy.offline.body}
      />

      {fullEmpty ? (
        <EmptyState
          title={conversationsCopy.empty.title}
          body={conversationsCopy.empty.body.replace(
            "{shadow}",
            shadow.shadowName,
          )}
          headingLevel={2}
          illustration={
            // The declared Empty thread asset; the headline carries the meaning for a reader.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src="/empty-thread.svg"
              alt={conversationsCopy.empty.illustrationAlt}
              className="w-full max-w-md"
              width={480}
              height={360}
            />
          }
          action={
            <TalkAction
              shadow={shadow}
              onTalkToShadow={onTalkToShadow}
            />
          }
        />
      ) : (
        <>
          <div className="flex flex-col gap-4">
            <div className="relative">
              <label htmlFor="conversation-search" className="sr-only">
                {conversationsCopy.searchLabel}
              </label>
              <Icon
                name="search"
                className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-text-secondary"
              />
              <Input
                id="conversation-search"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder={conversationsCopy.searchPlaceholder}
                className="pl-10"
              />
            </div>

            <div
              role="group"
              aria-label={conversationsCopy.filtersLabel}
              className="flex flex-wrap gap-2"
            >
              {FILTERS.map((candidate) => (
                <Button
                  key={candidate}
                  variant={filter === candidate ? "secondary" : "ghost"}
                  aria-pressed={filter === candidate}
                  onClick={() => setFilter(candidate)}
                >
                  {FILTER_LABELS[candidate]}
                </Button>
              ))}
            </div>
          </div>

          <div className="flex flex-col">
            <ul className="flex flex-col border-t border-border">
              <ShadowRow row={shadow} onTalkToShadow={onTalkToShadow} />
            </ul>

            <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-border py-4">
              <h2 className="text-heading-2 text-text-primary">
                {conversationsCopy.withFriends}
              </h2>
              {rows.length === 0 ? null : (
                <span className="font-mono text-caption text-text-secondary">
                  {conversationsCopy.count(filtered.length)}
                </span>
              )}
            </div>

            {rows.length === 0 ? (
              <div className="flex flex-col gap-3 py-6">
                <p className="max-w-prose text-body text-text-secondary">
                  {conversationsCopy.withFriendsEmpty.replace(
                    "{shadow}",
                    shadow.shadowName,
                  )}
                </p>
                <div>
                  <TalkAction
                    shadow={shadow}
                    onTalkToShadow={onTalkToShadow}
                    variant="outline"
                  />
                </div>
              </div>
            ) : filtered.length === 0 ? (
              <EmptyState
                title={conversationsCopy.noMatch.title}
                body={conversationsCopy.noMatch.body}
                headingLevel={3}
                action={
                  <div className="flex flex-wrap items-center justify-center gap-3">
                    <Button
                      variant="outline"
                      onClick={() => {
                        setQuery("");
                        setFilter("active");
                      }}
                    >
                      {conversationsCopy.noMatch.action}
                    </Button>
                    <TalkAction
                      shadow={shadow}
                      onTalkToShadow={onTalkToShadow}
                      variant="outline"
                    />
                  </div>
                }
              />
            ) : (
              <ul className="flex flex-col">
                {filtered.map((row) => (
                  <ThreadRow key={row.href} row={row} />
                ))}
              </ul>
            )}
          </div>

          {filtering && query.length > 0 ? (
            <div>
              <Button variant="ghost" onClick={() => setQuery("")}>
                {conversationsCopy.searchClear}
              </Button>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
