import type {
  AdminCaseDetail,
  ShadowStatus,
  UserStatus,
} from "../../lib/server/admin-api";
import {
  shadowStatusLabel,
  userStatusLabel,
} from "../../lib/format";
import type { BadgeTone } from "../ui/badge";
import { Badge } from "../ui/badge";
import { Section } from "../ui/card";

function userTone(status: UserStatus): BadgeTone {
  switch (status) {
    case "active":
      return "success";
    case "suspended":
      return "danger";
    case "pending":
      return "warning";
    case "deleted":
      return "neutral";
  }
}

function shadowTone(status: ShadowStatus): BadgeTone {
  switch (status) {
    case "active":
      return "success";
    case "paused":
      return "warning";
    case "revoked":
      return "danger";
  }
}

export interface AccountPanelProps {
  detail: AdminCaseDetail;
}

/** Owner and shadow status for the case (Screen 21). Reads are read-only. */
export function AccountPanel({ detail }: AccountPanelProps) {
  const { owner, shadow } = detail;

  return (
    <Section title="Accounts">
      <dl className="flex flex-col gap-3 text-caption">
        <div>
          <dt className="text-text-secondary">Owner</dt>
          <dd className="mt-1 flex flex-wrap items-center gap-2">
            {owner !== null && owner !== undefined ? (
              <>
                <span className="text-body text-text-primary">{owner.displayName}</span>
                <Badge tone={userTone(owner.status)} dot>
                  {userStatusLabel(owner.status)}
                </Badge>
                <span className="font-mono text-text-secondary">{owner.id}</span>
              </>
            ) : (
              <span className="text-text-secondary">Owner account not available.</span>
            )}
          </dd>
        </div>

        <div>
          <dt className="text-text-secondary">Shadow</dt>
          <dd className="mt-1 flex flex-wrap items-center gap-2">
            {shadow !== null && shadow !== undefined ? (
              <>
                <span className="text-body text-text-primary">{shadow.name}</span>
                <Badge tone={shadowTone(shadow.status)} dot>
                  {shadowStatusLabel(shadow.status)}
                </Badge>
                <span className="font-mono text-text-secondary">{shadow.id}</span>
              </>
            ) : (
              <span className="text-text-secondary">No shadow is attached to this case.</span>
            )}
          </dd>
        </div>

        {shadow !== null && shadow !== undefined ? (
          <div>
            <dt className="text-text-secondary">Shadow model</dt>
            <dd className="mt-1 font-mono text-text-primary">{shadow.modelVersion}</dd>
          </div>
        ) : null}
      </dl>
    </Section>
  );
}
