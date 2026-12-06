import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

export interface EmptyStateProps {
  readonly title: string;
  readonly body?: string;
  readonly illustration?: ReactNode;
  readonly action?: ReactNode;
  readonly headingLevel?: 1 | 2 | 3;
  readonly className?: string;
}

/**
 * The shared empty treatment. The screen supplies the declared illustration and the one action it
 * names; this primitive only sets the quiet, centred rhythm.
 */
export function EmptyState({
  title,
  body,
  illustration,
  action,
  headingLevel = 2,
  className,
}: EmptyStateProps) {
  const Heading = headingLevel === 1 ? "h1" : headingLevel === 3 ? "h3" : "h2";

  return (
    <div
      className={cx(
        "mx-auto flex w-full max-w-lg flex-col items-center gap-4 py-8 text-center",
        className,
      )}
    >
      {illustration === undefined ? null : (
        <div className="flex w-full justify-center">{illustration}</div>
      )}
      <div className="flex flex-col gap-2">
        <Heading className={headingLevel === 1 ? "text-display-2" : "text-heading-2"}>
          {title}
        </Heading>
        {body === undefined ? null : (
          <p className="text-body text-text-secondary">{body}</p>
        )}
      </div>
      {action === undefined ? null : <div className="flex flex-wrap justify-center gap-3">{action}</div>}
    </div>
  );
}
