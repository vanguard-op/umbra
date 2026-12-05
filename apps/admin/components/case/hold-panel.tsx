import {
  formatSeverity,
  formatUtc,
  holdCategoryLabel,
  holdStatusLabel,
} from "../../lib/format";
import type { MessageHold } from "../../lib/server/admin-api";

import { Badge } from "../ui";
import { HoldActions } from "./hold-actions";

export interface HoldPanelProps {
  hold?: MessageHold | null;
  caseId: string;
  canDecide: boolean;
}

function holdTone(status: MessageHold["status"]): "warning" | "success" | "danger" {
  if (status === "held") return "warning";
  if (status === "cleared") return "success";
  return "danger";
}

/**
 * Hold panel (Screen 21; FEAT-011).
 *
 * Shows the hold identifier, risk class, score, reason, review state, and
 * reviewer. Clear and Block appear only for a role that may decide the hold; a
 * decided hold reads as read-only with the reviewer and decision time.
 */
export function HoldPanel({ hold, caseId, canDecide }: HoldPanelProps) {
  return (
    <section aria-labelledby="hold-heading" className="flex flex-col gap-3">
      <h2 id="hold-heading" className="font-display text-heading-2">
        Safety hold
      </h2>

      {hold === undefined || hold === null ? (
        <p className="font-body text-body text-text-secondary">
          No safety hold is attached to this case.
        </p>
      ) : (
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={holdTone(hold.status)}>{holdStatusLabel(hold.status)}</Badge>
            <span className="font-body text-label text-text-primary">
              {holdCategoryLabel(hold.category)}
            </span>
            <span className="font-mono text-caption text-text-secondary">
              {hold.severity === null ? "No score" : `Score ${formatSeverity(hold.severity)}`}
            </span>
          </div>

          <p className="font-body text-body text-text-primary">{hold.reason}</p>

          <dl className="flex flex-col gap-1 font-body text-caption text-text-secondary">
            <div className="flex flex-wrap gap-2">
              <dt>Hold</dt>
              <dd className="font-mono text-text-primary">{hold.id}</dd>
            </div>
            <div className="flex flex-wrap gap-2">
              <dt>Held since</dt>
              <dd className="text-text-primary">{formatUtc(hold.createdAt)}</dd>
            </div>
          </dl>

          {hold.category === "unclassified" ? (
            <p className="font-body text-caption text-text-secondary">
              The safety check could not run, so the message stays held until a reviewer decides.
            </p>
          ) : null}

          {hold.status === "held" ? (
            canDecide ? (
              <HoldActions caseId={caseId} holdId={hold.id} />
            ) : (
              <p className="font-body text-caption text-text-secondary">
                Your role can read this hold but cannot decide it.
              </p>
            )
          ) : (
            <div className="flex flex-col gap-1 border-t border-border pt-3 font-body text-caption text-text-secondary">
              <p>
                {holdStatusLabel(hold.status)} by{" "}
                <span className="font-mono text-text-primary">
                  {hold.reviewedByUserId ?? "unknown reviewer"}
                </span>
              </p>
              <p>
                {hold.reviewedAt === null
                  ? "Decision time is unavailable."
                  : `Decided ${formatUtc(hold.reviewedAt)}`}
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
