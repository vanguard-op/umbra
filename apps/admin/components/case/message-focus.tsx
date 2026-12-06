import type { AdminCaseDetail } from "../../lib/server/admin-api";
import {
  formatUtc,
  messageStatusLabel,
  reportSourceLabel,
  senderTypeLabel,
} from "../../lib/format";
import { messageStatusTone } from "../signals";
import { Badge } from "../ui/badge";

export interface MessageFocusProps {
  detail: AdminCaseDetail;
}

/**
 * Screen 21's visual focus: the reported or held message and its disclosure
 * label. The tinted paper surface reads like a quotation, with the disclosure
 * held in the margin rather than pinned on as another badge. Everything else on
 * the screen is supporting context.
 */
export function MessageFocus({ detail }: MessageFocusProps) {
  const { report, messages } = detail;
  const message = messages.find((entry) => entry.id === report.messageId);
  const kicker =
    message?.status === "held"
      ? "Held message"
      : message?.status === "blocked"
        ? "Blocked message"
        : report.source === "safety_check"
          ? "Safety-check message"
          : "Reported message";

  return (
    <section
      aria-label="Message under review"
      className="border-y border-l-2 border-border border-l-dusk-500 bg-dusk-100 py-6 pl-4 pr-4 tablet:pl-5"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
          {kicker}
        </p>
        <Badge tone="accent">{reportSourceLabel(report.source)}</Badge>
      </div>

      {message !== undefined ? (
        <div className="mt-4 grid gap-5 desktop:grid-cols-[minmax(0,1fr)_minmax(0,0.42fr)] desktop:gap-7">
          <blockquote className="min-w-0">
            <h1 className="max-w-prose whitespace-pre-wrap break-words font-display text-heading-1 text-text-primary tablet:text-display-2">
              {message.body}
            </h1>
            <p className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-caption text-text-secondary">
              <span>{senderTypeLabel(message.senderType)}</span>
              <time className="font-mono" dateTime={message.createdAt}>
                {formatUtc(message.createdAt)}
              </time>
              <span className="break-all font-mono">{message.id}</span>
            </p>
          </blockquote>

          <aside className="min-w-0 border-t border-dusk-300 pt-4 desktop:border-l desktop:border-t-0 desktop:pl-5 desktop:pt-0">
            <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
              Disclosure
            </p>
            <p className="mt-2 font-display text-heading-2 text-text-primary">
              {message.disclosureLabel}
            </p>
            <div className="mt-3">
              <Badge tone={messageStatusTone(message.status)} dot>
                {messageStatusLabel(message.status)}
              </Badge>
            </div>
          </aside>
        </div>
      ) : (
        <>
          <h1 className="mt-3 font-display text-heading-1 text-text-primary">
            Reported message unavailable
          </h1>
          <p className="mt-3 max-w-prose text-body text-text-secondary">
            This message is no longer in the transcript. The case keeps its reference
            <span className="break-all font-mono"> {report.messageId}</span> so the decision
            stays tied to the original report.
          </p>
        </>
      )}
    </section>
  );
}
