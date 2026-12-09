/**
 * Copy for the group scope and the Group name sheet inside the rule editor (Screen 13, FEAT-005).
 *
 * The policy screen group owns its catalog; these three strings are the only group-state words the
 * rule editor adds beyond the existing policy copy.
 */
export const groupScopeCopy = {
  newGroup: "New group",
  noGroups: "No groups yet. Create one to scope a rule to a group.",
  scopeGroupEmpty: "This group has no member, so this rule governs no one yet.",
} as const;
