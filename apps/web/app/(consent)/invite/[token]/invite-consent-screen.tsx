import { getPublicApi, getSessionApi } from "../../../../lib/api/server";
import type { components } from "../../../../lib/api/schema";
import { readSession } from "../../../../lib/auth/session";
import { isRefreshTokenExpired } from "../../../../lib/auth/session-cookie";

import {
  InviteConsentView,
  type InviteConsentState,
} from "./invite-consent-view";

type User = components["schemas"]["User"];

/**
 * Resolves the shareable link for a signed-out, signed-in, or wrong-account visitor (Flow 2).
 *
 * The invitation context is a public read, so the inviter can be named before authentication. The
 * session is read only to choose the state: signed out routes into account creation or sign-in with
 * this route as the return path, the inviter's own account gets a share prompt, and everyone else
 * gets the consent step. The token never enters a product event (analytics: no event from the
 * invite page).
 */
export async function InviteConsentScreen({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;

  const session = await readSession();
  const signedIn = session !== null && !isRefreshTokenExpired(session);

  const invite = await getPublicApi().call("getInviteContext", {
    path: { inviteToken: token },
  });

  if (!invite.ok) {
    const state: InviteConsentState =
      invite.failure.code === "not_found" ? "invalid" : "error";
    return <InviteConsentView state={state} token={token} />;
  }

  let currentUser: User | null = null;
  if (signedIn) {
    const api = await getSessionApi();
    if (api !== null) {
      const me = await api.client.call("getCurrentUser");
      if (me.ok) currentUser = me.data;
    }
  }

  const state: InviteConsentState = !signedIn
    ? "signed-out"
    : currentUser !== null && currentUser.id === invite.data.inviter.id
      ? "own"
      : "consent";

  return (
    <InviteConsentView
      state={state}
      token={token}
      inviterName={invite.data.inviter.displayName}
      currentName={currentUser?.displayName}
    />
  );
}
