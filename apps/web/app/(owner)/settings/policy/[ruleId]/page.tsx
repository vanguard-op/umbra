import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "@/lib/api/server";
import { getMessages } from "@/lib/messages";

import { createGroupAction } from "../../../friends/group-actions";

import { ruleEditorCopy } from "../../copy";
import type { ScopeNames } from "../../format";
import { deleteRuleAction, saveRuleAction } from "../rule-actions";
import { RuleEditorView } from "./rule-editor-view";

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: `Policy rule · ${messages.shell.productName}`,
  description: ruleEditorCopy.intro,
};

type Params = Promise<{ ruleId: string }>;

const NEW_RULE_ID = "new";

/**
 * Screen 13: one rule, read server-side, with its scope names and the rules that may override it.
 *
 * `new` is the empty editor. Any other identifier that the gateway reports as not found renders the
 * declared missing state instead of an error, because the rule may have been deleted elsewhere.
 */
export default async function PolicyRulePage({
  params,
}: Readonly<{ params: Params }>) {
  const { ruleId } = await params;
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [ruleResult, rulesResult, friendshipsResult, groupsResult, userResult] =
    await Promise.all([
      ruleId === NEW_RULE_ID
        ? Promise.resolve(null)
        : session.client.call("getPolicyRule", { path: { ruleId } }),
      session.client.call("listPolicyRules", { query: { limit: 100 } }),
      session.client.call("listFriendships", {
        query: { status: "accepted", limit: 100 },
      }),
      session.client.call("listFriendGroups", { query: { limit: 100 } }),
      session.client.call("getCurrentUser"),
    ]);

  if (ruleResult !== null && !ruleResult.ok) {
    if (ruleResult.failure.code === "unauthenticated") redirect("/welcome");
  }

  const scopes: ScopeNames = {
    friendships:
      friendshipsResult.ok
        ? Object.fromEntries(
            friendshipsResult.data.items.map((item) => [
              item.friendship.id,
              item.counterpart.displayName,
            ]),
          )
        : {},
    groups: groupsResult.ok
      ? Object.fromEntries(
          groupsResult.data.items.map((group) => [group.id, group.name]),
        )
      : {},
  };

  const groupMemberCounts: Record<string, number> = {};
  if (groupsResult.ok) {
    const memberPages = await Promise.all(
      groupsResult.data.items.map((group) =>
        session.client.call("listFriendGroupMembers", {
          path: { groupId: group.id },
          query: { limit: 100 },
        }),
      ),
    );
    groupsResult.data.items.forEach((group, index) => {
      const page = memberPages[index];
      if (page !== undefined && page.ok) groupMemberCounts[group.id] = page.data.items.length;
    });
  }

  const missing =
    ruleResult !== null &&
    !ruleResult.ok &&
    ruleResult.failure.code === "not_found";
  const loadFailed =
    ruleResult !== null && !ruleResult.ok && ruleResult.failure.code !== "not_found";

  return (
    <RuleEditorView
      rule={ruleResult !== null && ruleResult.ok ? ruleResult.data : null}
      rules={rulesResult.ok ? rulesResult.data.items : []}
      scopes={scopes}
      groupMemberCounts={groupMemberCounts}
      timeZone={userResult.ok ? userResult.data.timeZone : "Etc/UTC"}
      locale={userResult.ok ? userResult.data.locale : "en-US"}
      missing={missing}
      loadFailed={loadFailed}
      retryHref={`/settings/policy/${encodeURIComponent(ruleId)}`}
      onSave={saveRuleAction}
      onDelete={deleteRuleAction}
      onCreateGroup={createGroupAction}
    />
  );
}
