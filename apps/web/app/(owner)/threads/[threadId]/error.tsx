"use client";

import Link from "next/link";

import { Alert, Button, buttonClassName } from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";

import { threadCopy } from "./thread-copy";

export interface ThreadErrorProps {
  readonly reset: () => void;
}

/** Route fallback for an unexpected render failure; the screen's own error states stay inline. */
export default function ThreadError({ reset }: ThreadErrorProps) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-4">
      <h1 className="text-heading-1 text-text-primary">{threadCopy.error.title}</h1>
      <Alert
        tone="error"
        title={threadCopy.error.title}
        action={
          <Button variant="outline" onClick={reset}>
            {threadCopy.error.retry}
          </Button>
        }
      >
        {threadCopy.error.body}
      </Alert>
      <Link href="/threads" className={cx(buttonClassName("ghost"), "self-start")}>
        {threadCopy.error.back}
      </Link>
    </div>
  );
}
