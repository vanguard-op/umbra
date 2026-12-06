import type { Action } from "../../lib/server/admin-api";
import { formatUtc } from "../../lib/format";
import type { BadgeTone } from "../ui/badge";
import { Badge } from "../ui/badge";
import { Section } from "../ui/card";

function riskTone(riskLevel: string): BadgeTone {
  switch (riskLevel.toLowerCase()) {
    case "high":
    case "critical":
      return "danger";
    case "medium":
      return "warning";
    case "low":
      return "success";
    default:
      return "neutral";
  }
}

export interface ActionHistoryProps {
  actions: readonly Action[];
}

/** The delegated actions in this thread (FEAT-014: action history on one screen). */
export function ActionHistory({ actions }: ActionHistoryProps) {
  return (
    <Section
      title="Action history"
      description={actions.length === 1 ? "1 action" : `${actions.length} actions`}
    >
      {actions.length === 0 ? (
        <p className="text-body text-text-secondary">No actions in this thread.</p>
      ) : (
        <ol className="divide-y divide-border">
          {actions.map((action) => (
            <li key={action.id} className="py-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-body text-text-primary">{action.description}</span>
                <Badge tone={riskTone(action.riskLevel)} className="capitalize">
                  {action.riskLevel}
                </Badge>
                <Badge tone="neutral" className="capitalize">
                  {action.status}
                </Badge>
              </div>
              <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-caption text-text-secondary">
                <span>{action.category}</span>
                <span>{action.targetService}</span>
                <time className="font-mono" dateTime={action.createdAt}>
                  {formatUtc(action.createdAt)}
                </time>
                <span className="font-mono">{action.id}</span>
              </p>
            </li>
          ))}
        </ol>
      )}
    </Section>
  );
}
