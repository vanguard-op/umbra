"use client";

/**
 * Screen 8's composer. Sending is the secondary action after the thread; offline it keeps the
 * written message in this tab and sends it when the connection returns, without storing the body
 * anywhere the product does not own (Screen 8 → Offline).
 */
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useTransition } from "react";

import { Alert, Button, Field, TextArea } from "../../../../components/primitives";

import { sendThreadMessage } from "./actions";
import { useOnline } from "../../friends/use-online";
import { threadCopy } from "./thread-copy";
import { failureMessage, newIdempotencyKey } from "./thread-format";

export interface ThreadComposerProps {
  readonly threadId: string;
  /** Present when the thread accepts no new messages; the reason is shown beside the control. */
  readonly readOnlyReason: string | null;
  /**
   * The owner-shadow conversation collects an intent and names it that way (Screen 8 → Intent
   * composer); a friend thread keeps the direct-message composer.
   */
  readonly mode?: "message" | "intent";
  /** The shadow's name, used by the intent prompt. */
  readonly shadowName?: string;
  /** Moves focus into the field when the route opened from the shadow row or the + action. */
  readonly focusOnMount?: boolean;
}

export function ThreadComposer({
  threadId,
  readOnlyReason,
  mode = "message",
  shadowName = threadCopy.header.yourShadow,
  focusOnMount = false,
}: ThreadComposerProps) {
  const router = useRouter();
  const online = useOnline();
  const fieldRef = useRef<HTMLTextAreaElement>(null);
  const [body, setBody] = useState("");
  const [queued, setQueued] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const sendingRef = useRef(false);
  const [, startTransition] = useTransition();

  const copy = mode === "intent" ? threadCopy.intent : threadCopy.composer;
  const placeholder =
    mode === "intent" ? copy.placeholder.replace("{shadow}", shadowName) : copy.placeholder;
  const readOnly = readOnlyReason !== null;
  const disabled = readOnly || busy;

  useEffect(() => {
    if (!focusOnMount || readOnly) return;
    fieldRef.current?.focus();
  }, [focusOnMount, readOnly]);

  function refresh() {
    startTransition(() => {
      router.refresh();
    });
  }

  useEffect(() => {
    if (!online || queued === null || sendingRef.current || readOnly) return;
    const text = queued;
    sendingRef.current = true;
    setQueued(null);
    void (async () => {
      const result = await sendThreadMessage({
        threadId,
        body: text,
        idempotencyKey: newIdempotencyKey(),
      });
      sendingRef.current = false;
      if (!result.ok) {
        // Keep the words in the composer for a manual retry; never loop an automatic resend.
        setBody(text);
        setError(failureMessage(result.failure));
        return;
      }
      setStatus(copy.sent);
      refresh();
    })();
  }, [online, queued, readOnly, threadId, copy.sent]);

  async function submit() {
    const text = body.trim();
    if (text.length === 0) {
      setFieldError(copy.empty);
      return;
    }
    if (text.length > 4000) {
      setFieldError(copy.tooLong);
      return;
    }
    setFieldError(null);
    setError(null);

    if (!online) {
      setQueued(text);
      setBody("");
      setStatus(copy.queued);
      return;
    }

    setBusy(true);
    const result = await sendThreadMessage({
      threadId,
      body: text,
      idempotencyKey: newIdempotencyKey(),
    });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    setBody("");
    setStatus(copy.sent);
    refresh();
  }

  return (
    <section aria-labelledby="thread-composer-heading" className="flex flex-col gap-3">
      <h2 id="thread-composer-heading" className="sr-only">
        {copy.label}
      </h2>

      {readOnly ? (
        <Alert tone="info">{readOnlyReason}</Alert>
      ) : null}

      {!online && !readOnly ? (
        <Alert tone="warning" title={threadCopy.offline.title}>
          {copy.offlineNote}
        </Alert>
      ) : null}

      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void submit();
        }}
      >
        <Field
          id="thread-message"
          label={copy.label}
          {...(fieldError === null ? {} : { error: fieldError })}
        >
          {(control) => (
            <TextArea
              {...control}
              ref={fieldRef}
              value={body}
              onChange={(event) => {
                setBody(event.target.value);
                setFieldError(null);
              }}
              placeholder={placeholder}
              disabled={disabled}
              maxLength={4000}
              rows={3}
            />
          )}
        </Field>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="submit"
            isPending={busy}
            disabled={disabled}
          >
            {online ? copy.send : copy.queue}
          </Button>
          {queued === null ? null : (
            <Button
              variant="ghost"
              onClick={() => {
                setQueued(null);
                setStatus("");
              }}
            >
              {threadCopy.offline.discard}
            </Button>
          )}
        </div>
      </form>

      {error === null ? null : <Alert tone="error">{error}</Alert>}

      <p role="status" aria-live="polite" className="text-caption text-text-secondary">
        {status}
      </p>
    </section>
  );
}
