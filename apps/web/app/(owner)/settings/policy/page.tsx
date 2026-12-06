import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getSessionApi } from "@/lib/api/server";
import { getMessages } from "@/lib/messages";

import { policyCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import type { ScopeNames } from "../format";
import { PolicyView } from "./policy-view";

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: `Policy · ${messages.shell.productName}`,
  description: policyCopy.intro,
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 12: the default decision card and the owner's custom rules.
 *
 * Rules are one personal read; friendship and group names are supporting reads used only to label a
 * scope. A failure to read the names degrades a row to "Removed friend or group" instead of hiding
 * the rule, while a failure to read the rules is the screen's own error state.
 */
export default async function PolicyPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [{ saved, deleted }, rulesResult, friendshipsResult, groupsResult, userResult] =
    await Promise.all([
      searchParams.then((params) => ({
        saved: firstValue(params.saved),
        deleted: firstValue(params.deleted),
      })),
      session.client.call("listPolicyRules", { query: { limit: 100 } }),
      session.client.call("listFriendships", {
        query: { status: "accepted", limit: 100 },
      }),
      session.client.call("listFriendGroups", { query: { limit: 100 } }),
      session.client.call("getCurrentUser"),
    ]);

  if (!rulesResult.ok) {
    if (rulesResult.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings"
          backLabel={policyCopy.back}
          title={policyCopy.title}
          intro={policyCopy.intro}
        />
        <Alert
          tone="error"
          title={policyCopy.errors.title}
          action={
            <ButtonLink href="/settings/policy" variant="outline">
              {policyCopy.errors.retry}
            </ButtonLink>
          }
        >
          {policyCopy.errors.body}
        </Alert>
      </div>
    );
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

  const notice = deleted === "1" ? "deleted" : saved === "1" ? "saved" : null;

  return (
    <PolicyView
      rules={rulesResult.data.items}
      scopes={scopes}
      locale={userResult.ok ? userResult.data.locale : "en-US"}
      notice={notice}
    />
  );
}
