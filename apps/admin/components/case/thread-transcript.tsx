import type { AdminCaseDetail } from "../../lib/server/admin-api";
import {
  formatUtc,
  messageStatusLabel,
  senderTypeLabel,
  threadStatusLabel,
} from "../../lib/format";
import {
  disclosureStateLabel,
  messageStatusTone,
  threadKindLabel,
} from "../signals";
import { Badge } from "../ui/badge";
import { Section } from "../ui/card";

export interface ThreadTranscriptProps {
  detail: AdminCaseDetail;
}

/** The thread in order, with sender labels, disclosure labels, and hold states. */
export function ThreadTranscript({ detail }: ThreadTranscriptProps) {
  const { messages, report, thread } = detail;
  const caseOpen = report.status === "open" || report.status === "triaged";

  return (
    <Section
      title="Thread transcript"
      description={
        messages.length === 1 ? "1 message" : `${messages.length} messages`
      }
    >
      {thread !== null && thread !== undefined ? (
        <p className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-caption text-text-secondary">
          <span>{threadKindLabel(thread.kind)}</span>
          <span>{threadStatusLabel(thread.status)}</span>
          <span>{disclosureStateLabel(thread.disclosureState)}</span>
          <time className="font-mono" dateTime={thread.lastMessageAt}>
            Last message {formatUtc(thread.lastMessageAt)}
          </time>
        </p>
      ) : null}

      {messages.length === 0 ? (
        <p className="text-body text-text-secondary">
          This thread has no messages in the transcript.
        </p>
      ) : (
        <ol className="divide-y divide-border">
          {messages.map((message) => {
            const isFocus = message.id === report.messageId;
            return (
              <li
                key={message.id}
                className={
                  isFocus
                    ? "border-l border-dusk-500 py-4 pl-3"
                    : "py-4"
                }
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-label text-text-primary">
                    {senderTypeLabel(message.senderType)}
                  </span>
                  <Badge tone={messageStatusTone(message.status)} dot>
                    {messageStatusLabel(message.status)}
                  </Badge>
                  <Badge tone="accent">{message.disclosureLabel}</Badge>
                  {isFocus && caseOpen ? (
                    <span className="text-caption text-text-secondary">
                      Under review
                    </span>
                  ) : null}
                </div>
                <p className="mt-2 max-w-prose whitespace-pre-wrap text-body text-text-primary">
                  {message.body}
                </p>
                <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-caption text-text-secondary">
                  <time className="font-mono" dateTime={message.createdAt}>
                    {formatUtc(message.createdAt)}
                  </time>
                  <span className="font-mono">{message.id}</span>
                </p>
              </li>
            );
          })}
        </ol>
      )}
    </Section>
  );
}
