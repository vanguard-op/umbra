import type { AdminCaseDetail } from "../../lib/server/admin-api";
import {
  formatSeverity,
  formatUtc,
  holdCategoryLabel,
  holdStatusLabel,
} from "../../lib/format";
import { holdStatusTone } from "../signals";
import { Badge } from "../ui/badge";
import { Section } from "../ui/card";
import type { DecideHoldAction } from "./actions";
import { HoldActions } from "./hold-actions";

export interface HoldPanelProps {
  detail: AdminCaseDetail;
  caseId: string;
  caseOpen: boolean;
  canDecideHold: boolean;
  action: DecideHoldAction;
}

/** The safety hold that reviews the reported message (Screen 21; FEAT-011). */
export function HoldPanel({
  detail,
  caseId,
  caseOpen,
  canDecideHold,
  action,
}: HoldPanelProps) {
  const { hold, report } = detail;

  if (hold === null || hold === undefined) {
    return (
      <Section title="Safety hold">
        <p className="text-body text-text-secondary">
          {report.holdId === null
            ? "No safety hold is attached to this case."
            : "The hold reference exists, but the hold could not be loaded."}
        </p>
        {report.holdId !== null ? (
          <p className="mt-2 font-mono text-caption text-text-secondary">{report.holdId}</p>
        ) : null}
      </Section>
    );
  }

  const held = hold.status === "held";
  const canAct = held && caseOpen && canDecideHold;

  return (
    <Section title="Safety hold" description={`Identifier ${hold.id}`}>
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={holdStatusTone(hold.status)} dot>
          {holdStatusLabel(hold.status)}
        </Badge>
        <Badge tone="warning">{holdCategoryLabel(hold.category)}</Badge>
        <span className="font-mono text-caption text-text-secondary">
          Score {formatSeverity(hold.severity)}
        </span>
      </div>

      <p className="mt-3 max-w-prose whitespace-pre-wrap text-body text-text-primary">
        {hold.reason}
      </p>

      <dl className="mt-4 grid grid-cols-2 gap-3 text-caption">
        <div>
          <dt className="text-text-secondary">Risk class</dt>
          <dd className="text-text-primary">{holdCategoryLabel(hold.category)}</dd>
        </div>
        <div>
          <dt className="text-text-secondary">Score</dt>
          <dd className="font-mono text-text-primary">{formatSeverity(hold.severity)}</dd>
        </div>
        <div>
          <dt className="text-text-secondary">Held since</dt>
          <dd className="font-mono text-text-primary">{formatUtc(hold.createdAt)}</dd>
        </div>
        <div>
          <dt className="text-text-secondary">Hold identifier</dt>
          <dd className="font-mono text-text-primary">{hold.id}</dd>
        </div>
        {hold.reviewedByUserId !== null ? (
          <div>
            <dt className="text-text-secondary">Reviewed by</dt>
            <dd className="font-mono text-text-primary">{hold.reviewedByUserId}</dd>
          </div>
        ) : null}
        {hold.reviewedAt !== null ? (
          <div>
            <dt className="text-text-secondary">Reviewed at</dt>
            <dd className="font-mono text-text-primary">{formatUtc(hold.reviewedAt)}</dd>
          </div>
        ) : null}
      </dl>

      {hold.category === "unclassified" ? (
        <p className="mt-3 text-caption text-text-secondary">
          The safety check could not classify this message, so it stays held for a human
          review.
        </p>
      ) : null}

      {held && !caseOpen ? (
        <p className="mt-3 text-caption text-text-secondary">
          The case is closed. The hold reads as a record.
        </p>
      ) : null}

      {held && caseOpen && !canDecideHold ? (
        <p className="mt-3 text-caption text-text-secondary">
          Awaiting a Trust &amp; Safety reviewer.
        </p>
      ) : null}

      {caseOpen && canDecideHold ? (
        <div className="mt-4">
          <HoldActions
            caseId={caseId}
            holdId={hold.id}
            canDecide={canDecideHold}
            held={held}
            action={action}
          />
        </div>
      ) : null}
    </Section>
  );
}
