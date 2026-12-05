import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { isPolicyCategory, type ScopeNames } from "../format";
import { PolicyView } from "./policy-view";

export const metadata: Metadata = {
  title: "Policy — Umbra",
};

/**
 * Screen 12: the default decision per action and the owner's rules.
 *
 * Rules, friendships, and groups load together so one row can name its scope. A failed read of the
 * social graph only costs a row its name; a failed rule read is the screen's error state.
 */
export default async function PolicyPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const params = await searchParams;
  const requested = Array.isArray(params.category) ? params.category[0] : params.category;
  const category = isPolicyCategory(requested) ? requested : undefined;

  const [rules, friendships, groups, user] = await Promise.all([
    api.client.call("listPolicyRules", { query: { limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
    api.client.call("getCurrentUser"),
  ]);

  const names: ScopeNames = {
    friendships: friendships.ok
      ? Object.fromEntries(
          friendships.data.items.map((item) => [
            item.friendship.id,
            item.counterpart.displayName,
          ]),
        )
      : {},
    groups: groups.ok
      ? Object.fromEntries(groups.data.items.map((group) => [group.id, group.name]))
      : {},
  };

  return (
    <PolicyView
      rules={rules.ok ? rules.data.items : []}
      names={names}
      category={category}
      locale={user.ok ? (user.data.locale ?? "en-US") : "en-US"}
      failed={!rules.ok}
    />
  );
}
