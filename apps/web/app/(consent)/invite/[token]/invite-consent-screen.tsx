import { getPublicApi, getSessionApi } from "@/lib/api/server";
import { readSession } from "@/lib/auth/session";

import {
  InviteConsentView,
  type InviteViewState,
} from "./invite-consent-view";

export interface InviteConsentScreenProps {
  readonly token: string;
}

function retryHref(token: string): string {
  return `/invite/${encodeURIComponent(token)}`;
}

/**
 * Reads the public invitation and projects it into one declared state (Flow 2; Screen 10).
 *
 * The read is public because the recipient opens the link before signing in. The inviter is named
 * before anything is requested, a used or expired token is a dead link rather than an error, and a
 * signed-in recipient sees the consent choice while a signed-out one is routed through Welcome and
 * returned here.
 */
export async function InviteConsentScreen({ token }: InviteConsentScreenProps) {
  const inviteToken = token.trim();
  if (inviteToken.length === 0) {
    return <InviteConsentView state={{ kind: "invalid" }} />;
  }

  const context = await getPublicApi().call("getInviteContext", {
    path: { inviteToken },
  });

  if (!context.ok) {
    const invalid =
      context.failure.code === "not_found" ||
      context.failure.code === "forbidden" ||
      context.failure.code === "conflict";
    const state: InviteViewState = invalid
      ? { kind: "invalid" }
      : { kind: "error", retryHref: retryHref(inviteToken) };
    return <InviteConsentView state={state} />;
  }

  const expiresAt = context.data.invite.expiresAt;
  const expiresAtMs = Date.parse(expiresAt);
  if (
    context.data.invite.status !== "pending" ||
    !Number.isFinite(expiresAtMs) ||
    expiresAtMs <= Date.now()
  ) {
    return <InviteConsentView state={{ kind: "invalid" }} />;
  }

  const inviterName = context.data.inviter.displayName;
  const session = await readSession();
  if (session === null) {
    return (
      <InviteConsentView
        state={{ kind: "signed-out", token: inviteToken, inviterName }}
      />
    );
  }

  const api = await getSessionApi();
  if (api === null) {
    return (
      <InviteConsentView
        state={{ kind: "signed-out", token: inviteToken, inviterName }}
      />
    );
  }

  const viewer = await api.client.call("getCurrentUser");
  if (!viewer.ok) {
    if (viewer.failure.code === "unauthenticated") {
      return (
        <InviteConsentView
          state={{ kind: "signed-out", token: inviteToken, inviterName }}
        />
      );
    }
    return (
      <InviteConsentView
        state={{ kind: "error", retryHref: retryHref(inviteToken) }}
      />
    );
  }

  if (viewer.data.status === "pending") {
    return (
      <InviteConsentView
        state={{ kind: "pending-age", token: inviteToken, inviterName }}
      />
    );
  }

  if (viewer.data.status !== "active") {
    return (
      <InviteConsentView
        state={{ kind: "error", retryHref: retryHref(inviteToken) }}
      />
    );
  }

  if (viewer.data.id === context.data.inviter.id) {
    return (
      <InviteConsentView
        state={{
          kind: "own",
          token: inviteToken,
          inviterName,
          viewerName: viewer.data.displayName,
        }}
      />
    );
  }

  return (
    <InviteConsentView
      state={{
        kind: "consent",
        token: inviteToken,
        inviterName,
        viewerName: viewer.data.displayName,
        expiresAt,
      }}
    />
  );
}
