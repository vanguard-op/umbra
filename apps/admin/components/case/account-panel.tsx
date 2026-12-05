import { shadowStatusLabel, userStatusLabel } from "../../lib/format";
import type { AdminUserView, ShadowView } from "../../lib/server/admin-api";

import { Badge } from "../ui";

export interface AccountPanelProps {
  owner?: AdminUserView | null;
  shadow?: ShadowView | null;
}

function accountTone(status: AdminUserView["status"]): "success" | "warning" | "danger" | "neutral" {
  if (status === "active") return "success";
  if (status === "suspended") return "danger";
  if (status === "pending") return "warning";
  return "neutral";
}

/** Account panel (Screen 21): the owner and shadow status for the case thread. */
export function AccountPanel({ owner, shadow }: AccountPanelProps) {
  return (
    <section aria-labelledby="account-heading" className="flex flex-col gap-3">
      <h2 id="account-heading" className="font-display text-heading-2">
        Accounts
      </h2>

      {owner === undefined || owner === null ? (
        <p className="font-body text-body text-text-secondary">
          No owner account is attached to this case.
        </p>
      ) : (
        <div className="flex flex-col gap-1">
          <span className="font-body text-caption text-text-secondary">Owner</span>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-body text-label font-medium text-text-primary">
              {owner.displayName}
            </span>
            <Badge tone={accountTone(owner.status)}>{userStatusLabel(owner.status)}</Badge>
          </div>
          <span className="font-mono text-caption text-text-secondary">{owner.id}</span>
        </div>
      )}

      {shadow === undefined || shadow === null ? null : (
        <div className="flex flex-col gap-1 border-t border-border pt-3">
          <span className="font-body text-caption text-text-secondary">Shadow</span>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-body text-label font-medium text-text-primary">
              {shadow.name}
            </span>
            <Badge tone={shadow.status === "active" ? "success" : "warning"}>
              {shadowStatusLabel(shadow.status)}
            </Badge>
          </div>
          <span className="font-mono text-caption text-text-secondary">
            Model {shadow.modelVersion}
          </span>
        </div>
      )}
    </section>
  );
}
