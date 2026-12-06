import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { inviteCopy } from "../copy";
import { InviteFriendView } from "./invite-view";

export const metadata: Metadata = {
  title: inviteCopy.title,
};

/**
 * Screen 11, Invite Friend. The owner's pending invitations are read here; the plaintext link token
 * is never part of this read and only exists in the composer after a successful create.
 */
export default async function InviteFriendPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, invites] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listInvites", { query: { limit: 100 } }),
  ]);

  return (
    <InviteFriendView
      initialInvites={invites.ok ? invites.data.items : []}
      initialNow={new Date().toISOString()}
      locale={user.ok ? user.data.locale : "en-US"}
      recentError={!invites.ok}
    />
  );
}
