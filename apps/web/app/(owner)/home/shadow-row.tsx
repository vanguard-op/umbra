import Link from "next/link";

import { Badge } from "../../../components/primitives";
import { cx } from "../../../lib/cn";

import { conversationsCopy } from "./copy";
import { RetryButton } from "./notices";
import { TalkToShadowForm, type TalkToShadowState } from "./talk-to-shadow";

export type ShadowRowState = "quiet" | "waiting" | "proposal";

/**
 * The owner's conversation with their own shadow, pinned above the friend list (Screen 7 → Shadow
 * row; Flow 12). Its state names what waits on the owner: a shadow reply, a spawned thread's
 * approval, or a thread proposal. Opening it always lands on the intent composer.
 */
export interface ShadowRowView {
  readonly shadowName: string;
  /** Absent until the conversation exists; the row then offers the one way to start it. */
  readonly href: string | null;
  readonly state: ShadowRowState;
  readonly stateLabel: string;
  readonly detail: string;
  readonly timeLabel: string;
  readonly timeIso?: string;
  /** The shadow read failed, so the row keeps its retry beside the name. */
  readonly error: boolean;
}

export interface ShadowRowProps {
  readonly row: ShadowRowView;
  readonly onTalkToShadow: (state: TalkToShadowState) => Promise<TalkToShadowState>;
}

function ShadowRowBody({ row }: { readonly row: ShadowRowView }) {
  const tone = row.state === "proposal" ? "warning" : row.state === "waiting" ? "accent" : "success";

  return (
    <>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <span className="font-mono text-caption text-dusk-700">
            {conversationsCopy.shadowRow.label}
          </span>
          <Badge tone={tone}>{row.stateLabel}</Badge>
          {row.error ? (
            <span className="text-caption text-text-secondary">
              {conversationsCopy.shadowRow.error}
            </span>
          ) : null}
        </div>
        <span className="truncate text-label text-text-primary">{row.shadowName}</span>
        <p className="max-w-prose text-body text-text-secondary">{row.detail}</p>
      </div>

      <time
        {...(row.timeIso === undefined ? {} : { dateTime: row.timeIso })}
        className="shrink-0 pt-1 font-mono text-caption text-text-secondary"
      >
        {row.timeLabel}
      </time>
    </>
  );
}

export function ShadowRow({ row, onTalkToShadow }: ShadowRowProps) {
  const rowClasses =
    "flex items-start justify-between gap-4 border-b border-border bg-dusk-100 px-3 py-4 transition-colors duration-150 motion-reduce:transition-none";

  return (
    <li>
      {row.href === null ? (
        <div className={cx(rowClasses, "flex-col gap-3")}>
          <div className="flex w-full items-start justify-between gap-4">
            <ShadowRowBody row={row} />
          </div>
          <TalkToShadowForm
            label={conversationsCopy.talkTo(row.shadowName)}
            action={onTalkToShadow}
          />
        </div>
      ) : (
        <Link
          href={row.href}
          aria-label={conversationsCopy.shadowRow.open(
            row.shadowName,
            row.stateLabel,
            row.detail,
          )}
          className={cx(rowClasses, "hover:bg-dusk-300")}
        >
          <ShadowRowBody row={row} />
        </Link>
      )}

      {row.error && row.href !== null ? (
        <div className="border-b border-border px-3 py-2">
          <RetryButton label={conversationsCopy.shadowRow.retry} />
        </div>
      ) : null}
    </li>
  );
}
