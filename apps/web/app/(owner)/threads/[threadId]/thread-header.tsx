import Link from "next/link";
import type { ReactNode } from "react";

import { Badge, Icon, buttonClassName } from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";

import { threadCopy } from "./thread-copy";
import type { ThreadStatus } from "./thread-types";

export interface ThreadHeaderProps {
  readonly title: string;
  readonly status: ThreadStatus;
  readonly options: ReactNode;
}

/** Screen 8 app bar: the friend, the agent badge, the thread state, and the options menu. */
export function ThreadHeader({ title, status, options }: ThreadHeaderProps) {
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
        <h1 className="text-heading-1 text-text-primary">{title}</h1>
        <Badge tone="accent">{threadCopy.header.agent}</Badge>
        {status === "paused" ? (
          <Badge tone="warning">{threadCopy.header.paused}</Badge>
        ) : status === "closed" ? (
          <Badge tone="neutral">{threadCopy.header.closed}</Badge>
        ) : null}
      </div>
    </header>
  );
}
