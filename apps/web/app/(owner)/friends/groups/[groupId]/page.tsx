import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../../lib/api/server";

import {
  addGroupMemberAction,
  deleteGroupAction,
  removeGroupMemberAction,
  renameGroupAction,
} from "../../group-actions";
import { groupEditorCopy } from "../../copy";
import {
  GroupEditorView,
  type AddableFriendView,
  type GroupMemberView,
} from "./group-editor-view";

export const metadata: Metadata = {
  title: groupEditorCopy.titleFallback,
};

type Params = Promise<{ groupId: string }>;

/**
 * Screen 26, Group Editor. The groups read is the only lookup the contract offers for one group;
 * the members read supplies the memberships, and the friendship read supplies each member's name and
 * whether the connection still stands. A member whose friendship is no longer accepted stays in the
 * list marked not connected, exactly as FEAT-005 and Screen 26 declare.
 */
export default async function GroupEditorPage({
  params,
}: Readonly<{ params: Params }>) {
  const { groupId } = await params;
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [groupsResult, friendshipsResult] = await Promise.all([
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
    api.client.call("listFriendships", { query: { limit: 100 } }),
  ]);

  const groups = groupsResult.ok ? groupsResult.data.items : [];
  const group = groups.find((item) => item.id === groupId) ?? null;

  const [membersResult, rulesResult] = await Promise.all([
    group === null
      ? Promise.resolve(null)
      : api.client.call("listFriendGroupMembers", {
          path: { groupId },
          query: { limit: 100 },
        }),
    group === null
      ? Promise.resolve(null)
      : api.client.call("listPolicyRules", { query: { limit: 100 } }),
  ]);

  const friendships = friendshipsResult.ok ? friendshipsResult.data.items : [];
  const names = new Map(
    friendships.map((item) => [item.counterpart.id, item.counterpart.displayName]),
  );
  const connected = new Map(
    friendships.map((item) => [
      item.counterpart.id,
      item.friendship.status === "accepted",
    ]),
  );

  const members: GroupMemberView[] =
    membersResult !== null && membersResult.ok
      ? membersResult.data.items.map((member) => ({
          userId: member.userId,
          name: names.get(member.userId) ?? groupEditorCopy.members.unknownName,
          connected: connected.get(member.userId) === true,
        }))
      : [];

  const acceptedFriends: AddableFriendView[] = friendships
    .filter((item) => item.friendship.status === "accepted")
    .map((item) => ({
      userId: item.counterpart.id,
      name: item.counterpart.displayName,
    }));

  const groupRuleCount =
    rulesResult !== null && rulesResult.ok
      ? rulesResult.data.items.filter(
          (rule) => rule.scopeType === "group" && rule.scopeId === groupId,
        ).length
      : 0;

  const missing = groupsResult.ok && group === null;
  const loadFailed =
    !groupsResult.ok ||
    !friendshipsResult.ok ||
    (group !== null &&
      (membersResult === null ||
        !membersResult.ok ||
        rulesResult === null ||
        !rulesResult.ok));

  return (
    <GroupEditorView
      group={group === null ? null : { id: group.id, name: group.name }}
      members={members}
      acceptedFriends={acceptedFriends}
      otherGroups={groups
        .filter((item) => item.id !== groupId)
        .map((item) => ({ id: item.id, name: item.name }))}
      groupRuleCount={groupRuleCount}
      missing={missing}
      loadFailed={loadFailed}
      retryHref={`/friends/groups/${encodeURIComponent(groupId)}`}
      onRename={renameGroupAction}
      onAddMember={addGroupMemberAction}
      onRemoveMember={removeGroupMemberAction}
      onDelete={deleteGroupAction}
    />
  );
}
