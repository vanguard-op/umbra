"use client";

import Link from "next/link";
import type { ReactNode } from "react";

import { Badge, type BadgeTone } from "../../../components/primitives";
import { cx } from "../../../lib/cn";
import { useTelemetry } from "../../../lib/telemetry";

export type ThreadKind = "shadow_shadow" | "owner_shadow";
export type ThreadRowStatus = "active" | "paused" | "closed";

export interface TrackedThreadLinkProps {
  href: string;
  /** The thread kind is the EVT-009 payload; omit it when the thread is not in the loaded page. */
  kind?: ThreadKind;
  className?: string;
  "aria-label"?: string;
  children: ReactNode;
}

/**
 * A navigation link to a thread that reports `thread_opened` (EVT-009) when the owner opens it.
 * Home uses it for the decision card and the active-thread rows; Conversations uses it for rows.
 */
export function TrackedThreadLink({
  href,
  kind,
  className,
  "aria-label": ariaLabel,
  children,
}: TrackedThreadLinkProps) {
  const telemetry = useTelemetry();

  return (
    <Link
      href={href}
      aria-label={ariaLabel}
      className={className}
      onClick={() => {
        if (kind !== undefined) telemetry.dispatch("thread_opened", { kind });
      }}
    >
      {children}
    </Link>
  );
}

export interface ThreadRowProps {
  href: string;
  kind: ThreadKind;
  status: ThreadRowStatus;
  name: string;
  preview: string;
  when: string;
  whenIso: string;
  waitingForOwner: boolean;
  /** The screen's next-action label for this row. */
  nextAction: string;
  /** Accessible name for the link; the row body is not repeated as the link name. */
  openLabel: string;
  /** Home keeps a single preview line; Conversations allows the declared two. */
  compact?: boolean;
}

function toneFor(status: ThreadRowStatus, waitingForOwner: boolean): BadgeTone {
  if (waitingForOwner) return "accent";
  if (status === "paused") return "warning";
  if (status === "closed") return "neutral";
  return "neutral";
}

/**
 * One conversation row, shared by Home and Conversations (Screens 6 and 7).
 *
 * Opening a row is the moment a thread becomes readable by the owner, so the link reports
 * `thread_opened` (EVT-009) before navigation. The row itself is not a card; it is the reading
 * surface of the list, and a waiting row takes the tinted step that makes the next action visible.
 */
export function ThreadRow({
  href,
  kind,
  status,
  name,
  preview,
  when,
  whenIso,
  waitingForOwner,
  nextAction,
  openLabel,
  compact = false,
}: ThreadRowProps) {
  return (
    <li>
      <TrackedThreadLink
        href={href}
        kind={kind}
        aria-label={openLabel}
        className={cx(
          "block rounded-md border p-4 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none",
          waitingForOwner
            ? "border-dusk-300 bg-dusk-100 hover:bg-dusk-300"
            : "border-border bg-surface-secondary hover:bg-ink-200",
        )}
      >
        <div className="flex items-baseline justify-between gap-3">
          <p className="truncate font-body text-body font-medium text-text-primary">{name}</p>
          <time
            dateTime={whenIso}
            className="shrink-0 font-mono text-caption text-text-secondary"
          >
            {when}
          </time>
        </div>
        <p
          className={cx(
            "mt-1 font-body text-body text-text-secondary",
            compact ? "line-clamp-1" : "line-clamp-2",
          )}
        >
          {preview}
        </p>
        <div className="mt-3">
          <Badge tone={toneFor(status, waitingForOwner)}>{nextAction}</Badge>
        </div>
      </TrackedThreadLink>
    </li>
  );
}
