import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { InviteView } from "./invite-view";

/**
 * Loads Screen 11 through C-001. Recent invites are the only server read: the link's plaintext token
 * is returned once by the create action and never again, so it never appears in a server-rendered
 * field, a URL, or a cache.
 */
export async function InviteScreen() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, invites] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listInvites", { query: { limit: 20 } }),
  ]);

  return (
    <InviteView
      invites={invites.ok ? invites.data.items : []}
      invitesError={!invites.ok}
      locale={user.ok ? user.data.locale : undefined}
    />
  );
}
