"use client";

/**
 * Screen 7, Conversations. The waiting row with the clearest next action sorts first, while the
 * search and the filter tabs stay quieter than the list (Screen 7 → Visual Focus).
 */
import { useMemo, useState } from "react";

import {
  Alert,
  Button,
  ButtonLink,
  EmptyState,
  Icon,
  Input,
} from "../../../components/primitives";

import { conversationsCopy } from "./copy";
import { OfflineNotice, RetryButton } from "./notices";
import { ThreadRow, type ThreadRowData } from "./thread-row";

type Filter = "active" | "waiting" | "closed";

const FILTERS: readonly Filter[] = ["active", "waiting", "closed"];

const FILTER_LABELS: Readonly<Record<Filter, string>> = {
  active: conversationsCopy.tabs.active,
  waiting: conversationsCopy.tabs.waiting,
  closed: conversationsCopy.tabs.closed,
};

export interface ConversationsViewProps {
  readonly rows: readonly ThreadRowData[];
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

export function ConversationsView({ rows, loadError }: ConversationsViewProps) {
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

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-display-2 text-text-primary">{conversationsCopy.title}</h1>
        <p className="text-body text-text-secondary">{conversationsCopy.subtitle}</p>
      </header>

      <OfflineNotice
        title={conversationsCopy.offline.title}
        body={conversationsCopy.offline.body}
      />

      {loadError ? (
        <Alert
          tone="error"
          title={conversationsCopy.errors.title}
          action={<RetryButton label={conversationsCopy.errors.retry} />}
        >
          {conversationsCopy.errors.body}
        </Alert>
      ) : rows.length === 0 ? (
        <EmptyState
          title={conversationsCopy.empty.title}
          body={conversationsCopy.empty.body}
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
          action={<ButtonLink href="/friends">{conversationsCopy.empty.action}</ButtonLink>}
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

            <p className="font-mono text-caption text-text-secondary">
              {conversationsCopy.count(filtered.length)}
            </p>
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              title={conversationsCopy.noMatch.title}
              body={conversationsCopy.noMatch.body}
              headingLevel={2}
              action={
                <Button
                  variant="outline"
                  onClick={() => {
                    setQuery("");
                    setFilter("active");
                  }}
                >
                  {conversationsCopy.noMatch.action}
                </Button>
              }
            />
          ) : (
            <ul className="flex flex-col border-t border-border">
              {filtered.map((row) => (
                <ThreadRow key={row.href} row={row} />
              ))}
            </ul>
          )}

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
