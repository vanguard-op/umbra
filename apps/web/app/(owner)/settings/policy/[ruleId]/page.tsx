import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../../lib/api/server";

import type { PolicyRule } from "../../format";
import { RuleEditorView } from "./rule-editor-view";

export const metadata: Metadata = {
  title: "Rule — Umbra",
};

/**
 * Screen 13: one policy rule, or a new one when the route names `new`.
 *
 * The rule, the owner's zone, the sibling rules, and the scope choices load together. A missing rule
 * and a failed read are different conditions: the first says the rule is gone, the second offers a
 * way back to Policy.
 */
export default async function RuleEditorPage({
  params,
}: {
  params: Promise<{ ruleId: string }>;
}) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const { ruleId } = await params;
  const isNew = ruleId === "new";

  const [ruleResult, user, rules, friendships, groups] = await Promise.all([
    isNew
      ? Promise.resolve(null)
      : api.client.call("getPolicyRule", { path: { ruleId } }),
    api.client.call("getCurrentUser"),
    api.client.call("listPolicyRules", { query: { limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
  ]);

  const rule: PolicyRule | undefined =
    ruleResult !== null && ruleResult.ok ? ruleResult.data : undefined;
  const loadError: "missing" | "error" | undefined =
    ruleResult === null || ruleResult.ok
      ? undefined
      : ruleResult.failure.code === "not_found"
        ? "missing"
        : "error";

  return (
    <RuleEditorView
      rule={rule}
      loadError={loadError}
      rules={rules.ok ? rules.data.items : []}
      friendships={
        friendships.ok
          ? friendships.data.items.map((item) => ({
              id: item.friendship.id,
              name: item.counterpart.displayName,
            }))
          : []
      }
      groups={
        groups.ok ? groups.data.items.map((group) => ({ id: group.id, name: group.name })) : []
      }
      locale={user.ok ? (user.data.locale ?? "en-US") : "en-US"}
      timeZone={user.ok ? (user.data.timeZone ?? "Etc/UTC") : "Etc/UTC"}
    />
  );
}
