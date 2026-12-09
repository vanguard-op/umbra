"use server";

/**
 * Friend-group mutations for Screens 9, 25, 26, and 13 (C-001, FEAT-005).
 *
 * The gateway already scopes every read and write to the session owner. Each action validates the
 * payload again before the write, maps a typed failure to a screen code, and revalidates every view
 * whose label, count, or summary the change affects.
 */
import { revalidatePath } from "next/cache";

import type { C001Client } from "../../../lib/api/client";
import type { ApiFailure } from "../../../lib/api/failures";
import { actionFailureCode, sessionClient } from "./action-support";
import type {
  CreateGroupResult,
  DeleteGroupResult,
  GroupFailureCode,
  GroupMemberResult,
  RenameGroupResult,
} from "./action-types";
import {
  groupNameIssue,
  normalizeGroupName,
  type GroupNameSource,
} from "./group-name";

/** Not-found is the group that vanished; the editor renders it as the missing state. */
function groupFailureCode(failure: ApiFailure): GroupFailureCode {
  if (failure.code === "not_found") return "missing";
  return actionFailureCode(failure);
}

function duplicateGroupName(
  name: string,
  groups: readonly GroupNameSource[],
  excludeId?: string,
): string | undefined {
  const issue = groupNameIssue(name, groups, excludeId);
  return issue !== null && issue.kind === "duplicate" ? issue.name : undefined;
}

async function groupSources(client: C001Client): Promise<readonly GroupNameSource[] | null> {
  const result = await client.call("listFriendGroups", { query: { limit: 100 } });
  return result.ok ? result.data.items : null;
}

/** Refreshes the screens whose group labels, counts, or summaries a group change touches. */
function revalidateGroups(groupId?: string): void {
  revalidatePath("/friends");
  revalidatePath("/friends/groups");
  if (groupId !== undefined) revalidatePath(`/friends/groups/${groupId}`);
  // A rename or membership change reaches every group-scoped rule summary under Policy.
  revalidatePath("/settings/policy", "layout");
}

/**
 * Creates one named group (Screen 25 → Group name sheet). An empty group is legal: its rules simply
 * govern no one until a member joins (FEAT-005).
 *
 * C-001 lists `409` for a duplicate name, but the service currently has no uniqueness guard; the
 * action therefore checks the owner's current groups before the write so the inline duplicate state
 * is enforced on every client, not only in the form.
 */
export async function createGroupAction(input: { name: string }): Promise<CreateGroupResult> {
  const raw = typeof input?.name === "string" ? input.name : "";
  const name = normalizeGroupName(raw);
  if (groupNameIssue(name, []) !== null) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const groups = await groupSources(auth.client);
  if (groups === null) return { ok: false, code: "unavailable" };

  const duplicateName = duplicateGroupName(name, groups);
  if (duplicateName !== undefined) {
    return { ok: false, code: "duplicate", duplicateName };
  }

  const result = await auth.client.call("createFriendGroup", { body: { name } });
  if (!result.ok) {
    if (result.failure.code === "conflict") {
      return { ok: false, code: "duplicate", duplicateName: name };
    }
    return { ok: false, code: groupFailureCode(result.failure) };
  }

  revalidateGroups();
  return { ok: true, group: result.data };
}

/** Renames one group (Screen 26 → Name field). The group's own current name is not a duplicate. */
export async function renameGroupAction(input: {
  groupId: string;
  name: string;
}): Promise<RenameGroupResult> {
  const groupId = typeof input?.groupId === "string" ? input.groupId.trim() : "";
  const raw = typeof input?.name === "string" ? input.name : "";
  if (groupId.length === 0) return { ok: false, code: "invalid" };

  const name = normalizeGroupName(raw);
  if (groupNameIssue(name, []) !== null) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const groups = await groupSources(auth.client);
  if (groups === null) return { ok: false, code: "unavailable" };

  const duplicateName = duplicateGroupName(name, groups, groupId);
  if (duplicateName !== undefined) {
    return { ok: false, code: "duplicate", duplicateName };
  }

  const result = await auth.client.call("updateFriendGroup", {
    path: { groupId },
    body: { name },
  });
  if (!result.ok) {
    if (result.failure.code === "conflict") {
      return { ok: false, code: "duplicate", duplicateName: name };
    }
    return { ok: false, code: groupFailureCode(result.failure) };
  }

  revalidateGroups(groupId);
  return { ok: true, group: result.data };
}

/** Adds one accepted friend's membership (Screen 26 → Add member sheet). */
export async function addGroupMemberAction(input: {
  groupId: string;
  userId: string;
}): Promise<GroupMemberResult> {
  const groupId = typeof input?.groupId === "string" ? input.groupId.trim() : "";
  const userId = typeof input?.userId === "string" ? input.userId.trim() : "";
  if (groupId.length === 0 || userId.length === 0) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("addFriendGroupMember", {
    path: { groupId },
    body: { userId },
  });
  if (!result.ok) {
    // The membership contract answers 409 when the friend is already in the group.
    if (result.failure.code === "conflict") return { ok: false, code: "conflict" };
    return { ok: false, code: groupFailureCode(result.failure) };
  }

  revalidateGroups(groupId);
  return { ok: true };
}

/** Removes one membership, leaving the group and its rules unchanged (FEAT-005). */
export async function removeGroupMemberAction(input: {
  groupId: string;
  userId: string;
}): Promise<GroupMemberResult> {
  const groupId = typeof input?.groupId === "string" ? input.groupId.trim() : "";
  const userId = typeof input?.userId === "string" ? input.userId.trim() : "";
  if (groupId.length === 0 || userId.length === 0) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("removeFriendGroupMember", {
    path: { groupId, userId },
  });
  if (!result.ok) return { ok: false, code: groupFailureCode(result.failure) };

  revalidateGroups(groupId);
  return { ok: true };
}

/**
 * Deletes a group with its memberships and every group-scoped rule (Screen 26 → Delete group).
 *
 * C-001 revision 16 refuses the delete with `409` while a rule still scopes to the group, while
 * Screen 26 and FEAT-005 require the confirmed delete to remove those rules too. The action makes
 * the documented behaviour reachable through the contract: it attempts the delete, and on that
 * conflict removes the group-scoped rules and retries once. Rules for any other scope or group are
 * never touched. The service should eventually move this into one transaction; until then the
 * screen's confirmation states exactly what the two-step write does.
 */
export async function deleteGroupAction(groupIdInput: string): Promise<DeleteGroupResult> {
  const groupId =
    typeof groupIdInput === "string" ? groupIdInput.trim() : "";
  if (groupId.length === 0) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const first = await auth.client.call("deleteFriendGroup", { path: { groupId } });
  if (first.ok) {
    revalidateGroups(groupId);
    return { ok: true };
  }
  if (first.failure.code !== "conflict") {
    return { ok: false, code: groupFailureCode(first.failure) };
  }

  const rules = await auth.client.call("listPolicyRules", { query: { limit: 100 } });
  if (!rules.ok) return { ok: false, code: groupFailureCode(rules.failure) };

  const groupRules = rules.data.items.filter(
    (rule) => rule.scopeType === "group" && rule.scopeId === groupId,
  );
  for (const rule of groupRules) {
    const removed = await auth.client.call("deletePolicyRule", {
      path: { ruleId: rule.id },
    });
    if (!removed.ok) return { ok: false, code: groupFailureCode(removed.failure) };
  }

  const second = await auth.client.call("deleteFriendGroup", { path: { groupId } });
  if (!second.ok) return { ok: false, code: groupFailureCode(second.failure) };

  revalidateGroups(groupId);
  return { ok: true };
}
