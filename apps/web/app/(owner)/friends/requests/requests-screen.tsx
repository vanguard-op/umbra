import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { RequestsView } from "./requests-view";

export type RequestsSearchParams = Promise<Record<string, string | string[] | undefined>>;

export type InviteOutcome = "resolved" | "declined" | null;

function single(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function parseInviteOutcome(value: string | undefined): InviteOutcome {
  if (value === "resolved") return "resolved";
  if (value === "declined") return "declined";
  return null;
}

/**
 * Loads Screen 10 through C-001. The consent step for an invite returns here with `invite=resolved`
 * or `invite=declined`, so the screen can confirm what happened without keeping the token in the URL.
 *
 * The caller's id is needed to tell an incoming request (the owner decides) from an outgoing one
 * (the other side decides); if either read fails the screen shows its error state instead of guessing.
 */
export async function RequestsScreen({ searchParams }: { searchParams: RequestsSearchParams }) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const params = await searchParams;
  const inviteOutcome = parseInviteOutcome(single(params.invite));

  const [user, pending] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listFriendships", { query: { status: "pending", limit: 100 } }),
  ]);

  return (
    <RequestsView
      currentUserId={user.ok ? user.data.id : ""}
      pending={pending.ok ? pending.data.items : []}
      error={!user.ok || !pending.ok}
      inviteOutcome={inviteOutcome}
    />
  );
}
