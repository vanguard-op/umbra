"use client";

/**
 * Screen 8 app bar: the friend, the agent badge, the thread state, and the options menu.
 *
 * The identity block is a button that opens the shadow profile sheet (FEAT-009); the badge stays
 * beside it so the header keeps naming the agent after the sheet closes.
 */
import Link from "next/link";
import { useState, type ReactNode } from "react";

import { Badge, Icon, buttonClassName } from "../../../../components/primitives";
import { focusRing } from "../../../../components/primitives/focus";
import { cx } from "../../../../lib/cn";

import { threadCopy } from "./thread-copy";
import { ShadowProfileSheet, type ShadowProfileData } from "./thread-shadow-profile";
import type { ThreadStatus } from "./thread-types";

export interface ThreadHeaderProps {
  readonly threadId: string;
  readonly title: string;
  readonly status: ThreadStatus;
  /** The shadow and contact state the profile sheet renders (Screen 8 → Shadow profile). */
  readonly profile: ShadowProfileData;
  readonly options: ReactNode;
}

export function ThreadHeader({
  threadId,
  title,
  status,
  profile,
  options,
}: ThreadHeaderProps) {
  const [profileOpen, setProfileOpen] = useState(false);

  return (
    <header className="flex flex-col gap-3 border-b border-border pb-4">
      <div className="flex items-center justify-between gap-2">
        <Link href="/threads" className={cx(buttonClassName("ghost"), "-ml-3 px-3")}>
          <Icon name="chevron-left" size="sm" />
          {threadCopy.header.back}
        </Link>
        {options}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <h1 className="text-heading-1 text-text-primary">
          <button
            type="button"
            aria-haspopup="dialog"
            aria-expanded={profileOpen}
            onClick={() => setProfileOpen(true)}
            className={cx(
              "inline-flex items-center gap-2 rounded-sm text-left transition-colors duration-150 motion-reduce:transition-none hover:text-dusk-700",
              focusRing,
            )}
          >
            {title}
            <Icon name="chevron-down" size="sm" className="text-text-secondary" />
            <span className="sr-only">{threadCopy.profile.open}</span>
          </button>
        </h1>
        <Badge tone="accent">{threadCopy.header.agent}</Badge>
        {status === "paused" ? (
          <Badge tone="warning">{threadCopy.header.paused}</Badge>
        ) : status === "closed" ? (
          <Badge tone="neutral">{threadCopy.header.closed}</Badge>
        ) : null}
      </div>

      <ShadowProfileSheet
        threadId={threadId}
        data={profile}
        open={profileOpen}
        onClose={() => setProfileOpen(false)}
      />
    </header>
  );
}
