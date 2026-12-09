import Link from "next/link";

import { Badge, type BadgeTone } from "../../../components/primitives";
import { cx } from "../../../lib/cn";

/**
 * The pending approval summary a waiting row leads with (Screen 7 → Thread row, Waiting).
 * The contract sends only these fields; the message preview stays the row's second line.
 */
export interface ThreadRowDecision {
  readonly description: string;
  readonly categoryLabel: string;
  readonly costLabel: string | null;
  readonly expiresLabel: string | null;
}

export interface ThreadRowData {
  readonly href: string;
  readonly name: string;
  readonly preview: string;
  readonly timeLabel: string;
  readonly timeIso?: string;
  readonly status: "active" | "paused" | "closed";
  readonly statusLabel: string;
  readonly statusTone: BadgeTone | null;
  readonly waiting: boolean;
  readonly decision: ThreadRowDecision | null;
  /** Names the shadow that opened this thread from a proposal (Screen 7 → Thread row, Spawned). */
  readonly spawnedLabel: string | null;
  readonly ariaLabel: string;
}

export interface ThreadRowProps {
  readonly row: ThreadRowData;
}

/**
 * One conversation row, shared by Home's active list and Conversations (Screens 6 and 7).
 *
 * The row with the clearest next action is the focus on Conversations, so a waiting row carries
 * the accent rule and its status in words, and names the pending decision before the latest
 * message. Every row keeps the timestamp even when the preview or the decision truncates
 * (Screen 7 → Thread row, Long text).
 */
export function ThreadRow({ row }: ThreadRowProps) {
  return (
    <li>
      <Link
        href={row.href}
        aria-label={row.ariaLabel}
        className={cx(
          "group relative flex items-start justify-between gap-4 border-b border-border py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
          row.waiting && "border-l-2 border-l-dusk-500 pl-4",
        )}
      >
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <span className="truncate text-label text-text-primary">{row.name}</span>
            {row.statusTone === null ? null : (
              <Badge tone={row.statusTone}>{row.statusLabel}</Badge>
            )}
            {row.spawnedLabel === null ? null : (
              <Badge>{row.spawnedLabel}</Badge>
            )}
          </div>

          {row.decision === null ? null : (
            <div className="flex min-w-0 flex-col gap-0.5">
              <p className="line-clamp-2 text-body text-text-primary">
                {row.decision.description}
              </p>
              <p className="flex min-w-0 flex-wrap items-center gap-x-3 font-mono text-caption text-text-secondary">
                <span>{row.decision.categoryLabel}</span>
                {row.decision.costLabel === null ? null : (
                  <span className="text-text-primary">{row.decision.costLabel}</span>
                )}
                {row.decision.expiresLabel === null ? null : (
                  <span>{row.decision.expiresLabel}</span>
                )}
              </p>
            </div>
          )}

          <p className="line-clamp-2 text-body text-text-secondary">{row.preview}</p>
        </div>

        <time
          {...(row.timeIso === undefined ? {} : { dateTime: row.timeIso })}
          className="shrink-0 pt-1 font-mono text-caption text-text-secondary"
        >
          {row.timeLabel}
        </time>
      </Link>
    </li>
  );
}
