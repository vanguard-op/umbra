import {
  formatUtc,
  messageStatusLabel,
  senderTypeLabel,
} from "../../lib/format";
import type { Message, Report } from "../../lib/server/admin-api";

import { Badge } from "../ui";
import { cx } from "../../lib/cn";

export interface ThreadTranscriptProps {
  messages: Message[];
  report: Report;
  holdMessageId: string | null;
}

function messageStatusTone(
  status: Message["status"],
): "neutral" | "warning" | "danger" {
  if (status === "held") return "warning";
  if (status === "blocked" || status === "failed") return "danger";
  return "neutral";
}

/**
 * Thread transcript (Screen 21).
 *
 * The reported or held message is the visual focus: it carries the reported or
 * held label and a tinted surface, and the disclosure label sits beside its body.
 * The agent label names who wrote each message so a reviewer never has to infer
 * it from tone.
 */
export function ThreadTranscript({ messages, report, holdMessageId }: ThreadTranscriptProps) {
  if (messages.length === 0) {
    return (
      <section aria-labelledby="transcript-heading">
        <h2 id="transcript-heading" className="font-display text-heading-2">
          Thread
        </h2>
        <p className="mt-3 font-body text-body text-text-secondary">
          No messages were attached to this case.
        </p>
      </section>
    );
  }

  return (
    <section aria-labelledby="transcript-heading" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="transcript-heading" className="font-display text-heading-2">
          Thread
        </h2>
        <span className="font-mono text-caption text-text-secondary">
          {messages.length} {messages.length === 1 ? "message" : "messages"}
        </span>
      </div>

      <ol className="flex flex-col gap-3">
        {messages.map((message) => {
          const reported = message.id === report.messageId;
          const heldMessage = message.id === holdMessageId || message.status === "held";
          const blocked = message.status === "blocked";
          const focused = reported || heldMessage || blocked;

          return (
            <li
              key={message.id}
              className={cx(
                "flex flex-col gap-2 rounded-md border p-4",
                focused
                  ? "border-border bg-surface-secondary shadow-1"
                  : "border-transparent bg-surface-secondary/60",
                blocked ? "border-l-4 border-l-crimson-500" : "",
                heldMessage && !blocked ? "border-l-4 border-l-clay-500" : "",
              )}
            >
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-body text-label font-medium text-text-primary">
                  {senderTypeLabel(message.senderType)}
                </span>
                <Badge tone="accent">{message.disclosureLabel}</Badge>
                <Badge tone={messageStatusTone(message.status)}>
                  {messageStatusLabel(message.status)}
                </Badge>
                {reported ? <Badge tone="neutral">Reported message</Badge> : null}
                <span className="ml-auto font-mono text-caption text-text-secondary">
                  {formatUtc(message.createdAt)}
                </span>
              </div>

              <p className="max-w-prose whitespace-pre-wrap font-body text-body-lg text-text-primary">
                {message.body}
              </p>

              {heldMessage ? (
                <p className="font-body text-caption text-clay-700">
                  The safety check withheld this message before it could send.
                </p>
              ) : null}
              {blocked ? (
                <p className="font-body text-caption text-crimson-700">
                  A reviewer blocked this message. It will not send.
                </p>
              ) : null}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
