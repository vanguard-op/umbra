"use client";

/**
 * Screen 8 → Blocked and Unavailable notices (FEAT-010, Flow 5).
 *
 * A block the viewer placed names the other person and offers Unblock; a block placed on the viewer
 * says only that contact is unavailable, with no block label. Both leave the thread read-only, so
 * this leaf owns the notice and the one write that clears it, never the conversation.
 */
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { Alert, Button } from "../../../../components/primitives";

import { unblockThreadPerson } from "./actions";
import { threadCopy, fill } from "./thread-copy";
import { failureMessage } from "./thread-format";
import type { Block } from "./thread-types";

export interface ThreadBlockNoticeProps {
  readonly threadId: string;
  readonly counterpartName: string;
  /** The viewer's block of the other person, if one exists. */
  readonly block?: Block | null;
  /** The other person blocked the viewer; no block label and no Unblock is shown. */
  readonly unavailable?: boolean;
}

export function ThreadBlockNotice({
  threadId,
  counterpartName,
  block = null,
  unavailable = false,
}: ThreadBlockNoticeProps) {
  const router = useRouter();
  const [, startTransition] = useTransition();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");

  if (unavailable) {
    return (
      <Alert tone="info" title={threadCopy.block.unavailableTitle}>
        {threadCopy.block.unavailableBody}
      </Alert>
    );
  }

  if (block === null) return null;

  async function unblock(): Promise<void> {
    if (block === null || busy) return;
    setBusy(true);
    setError(null);
    const result = await unblockThreadPerson({ threadId, blockId: block.id });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    setAnnouncement(fill(threadCopy.block.unblocked, { name: counterpartName }));
    startTransition(() => {
      router.refresh();
    });
  }

  return (
    <Alert
      tone="warning"
      title={fill(threadCopy.block.blockedTitle, { name: counterpartName })}
      action={
        <Button variant="secondary" onClick={() => void unblock()} isPending={busy}>
          {busy ? threadCopy.block.unblocking : threadCopy.block.unblock}
        </Button>
      }
    >
      <div className="flex flex-col gap-2">
        <p>{threadCopy.block.blockedBody}</p>
        {error === null ? null : (
          <p role="alert" className="text-caption text-crimson-700">
            {error}
          </p>
        )}
        {announcement.length > 0 ? (
          <p role="status" aria-live="polite" className="text-caption">
            {announcement}
          </p>
        ) : null}
      </div>
    </Alert>
  );
}
