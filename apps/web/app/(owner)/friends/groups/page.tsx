import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { createGroupAction } from "../group-actions";
import { groupsCopy } from "../copy";
import { GroupsView, type GroupSummaryView } from "./groups-view";

export const metadata: Metadata = {
  title: groupsCopy.title,
};

/**
 * Screen 25, Friend Groups. Each row's count comes from the group's membership page; a failed
 * membership read makes the row data incomplete, so it becomes the screen's declared error rather
 * than a count that silently reads zero.
 */
export default async function FriendGroupsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const groupsResult = await api.client.call("listFriendGroups", {
    query: { limit: 100 },
  });

  let groups: GroupSummaryView[] = [];
  let membersFailed = false;

  if (groupsResult.ok) {
    const memberPages = await Promise.all(
      groupsResult.data.items.map((group) =>
        api.client.call("listFriendGroupMembers", {
          path: { groupId: group.id },
          query: { limit: 100 },
        }),
      ),
    );
    membersFailed = memberPages.some((page) => !page.ok);
    groups = groupsResult.data.items.map((group, index) => {
      const page = memberPages[index];
      return {
        id: group.id,
        name: group.name,
        memberCount: page !== undefined && page.ok ? page.data.items.length : 0,
      };
    });
  }

  return (
    <GroupsView
      groups={groups}
      loadError={!groupsResult.ok || membersFailed}
      onCreateGroup={createGroupAction}
    />
  );
}
