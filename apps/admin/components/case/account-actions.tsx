"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import type { AdminUserView, ShadowView } from "../../lib/server/admin-api";
import { Button } from "../ui/button";
import { Section } from "../ui/card";
import type {
  SuspendAccountAction,
  SuspendShadowAction,
  WarnAccountAction,
} from "./actions";
import { ReasonDialog } from "./reason-dialog";

type DialogKind = "shadow" | "account" | "warning";

const SUCCESS: Readonly<Record<DialogKind, string>> = {
  shadow: "Shadow suspended. The audit entry is written.",
  account: "Account suspended. The audit entry is written.",
  warning: "Warning recorded. The audit entry is written.",
};

export interface AccountActionsProps {
  caseId: string;
  owner: AdminUserView | null | undefined;
  shadow: ShadowView | null | undefined;
  caseOpen: boolean;
  canEnforce: boolean;
  suspendShadowAction: SuspendShadowAction;
  suspendAccountAction: SuspendAccountAction;
  warnAccountAction: WarnAccountAction;
}

/**
 * The Screen 21 account controls: suspend the shadow, suspend the owner, or
 * record a warning. Every control opens a reason-first dialog; Support sees no
 * control and the shell states the boundary once.
 */
export function AccountActions({
  caseId,
  owner,
  shadow,
  caseOpen,
  canEnforce,
  suspendShadowAction,
  suspendAccountAction,
  warnAccountAction,
}: AccountActionsProps) {
  const router = useRouter();
  const [dialog, setDialog] = useState<DialogKind | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  if (!caseOpen || !canEnforce) return null;

  const suspendableShadow =
    shadow !== null && shadow !== undefined && shadow.status !== "revoked";
  const suspendableOwner =
    owner !== null &&
    owner !== undefined &&
    owner.status !== "suspended" &&
    owner.status !== "deleted";
  const warnableOwner =
    owner !== null && owner !== undefined && owner.status !== "deleted";

  if (!suspendableShadow && !suspendableOwner && !warnableOwner) return null;

  function onSuccess(kind: DialogKind): void {
    setMessage(SUCCESS[kind]);
    setDialog(null);
    router.refresh();
  }

  return (
    <Section title="Account actions">
      <p className="text-body text-text-secondary">
        Each action needs a reason and is audited before it takes effect.
      </p>

      <div className="mt-3 flex flex-wrap gap-2">
        {suspendableShadow && shadow !== null && shadow !== undefined ? (
          <Button variant="primary" onClick={() => setDialog("shadow")}>
            Suspend shadow
          </Button>
        ) : null}
        {suspendableOwner && owner !== null && owner !== undefined ? (
          <Button variant="destructive" onClick={() => setDialog("account")}>
            Suspend account
          </Button>
        ) : null}
        {warnableOwner && owner !== null && owner !== undefined ? (
          <Button variant="outline" onClick={() => setDialog("warning")}>
            Warn account
          </Button>
        ) : null}
      </div>

      <p
        role="status"
        aria-live="polite"
        className={message === null ? "sr-only" : "mt-3 text-caption text-text-secondary"}
      >
        {message ?? ""}
      </p>

      {dialog === "shadow" && shadow !== null && shadow !== undefined ? (
        <ReasonDialog
          open
          onClose={() => setDialog(null)}
          title="Suspend shadow"
          description="This stops the shadow from sending or acting. The audit entry records your name, role, reason, and the time."
          confirmLabel="Suspend shadow"
          confirmVariant="primary"
          idPrefix="suspend-shadow"
          submit={(reason) =>
            suspendShadowAction({ caseId, shadowId: shadow.id, reason })
          }
          onSuccess={() => onSuccess("shadow")}
        />
      ) : null}

      {dialog === "account" && owner !== null && owner !== undefined ? (
        <ReasonDialog
          open
          onClose={() => setDialog(null)}
          title="Suspend account"
          description="This suspends the owner's account. The audit entry records your name, role, reason, and the time."
          confirmLabel="Suspend account"
          confirmVariant="destructive"
          idPrefix="suspend-account"
          submit={(reason) =>
            suspendAccountAction({ caseId, userId: owner.id, reason })
          }
          onSuccess={() => onSuccess("account")}
        />
      ) : null}

      {dialog === "warning" && owner !== null && owner !== undefined ? (
        <ReasonDialog
          open
          onClose={() => setDialog(null)}
          title="Warn account"
          description="This records a warning on the account. The audit entry, with your name, role, reason, and the time, is the only stored record."
          confirmLabel="Record warning"
          confirmVariant="outline"
          idPrefix="warn-account"
          submit={(reason) => warnAccountAction({ caseId, userId: owner.id, reason })}
          onSuccess={() => onSuccess("warning")}
        />
      ) : null}
    </Section>
  );
}
