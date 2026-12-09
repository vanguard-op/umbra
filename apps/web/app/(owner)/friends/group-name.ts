/**
 * Group-name rules shared by Screens 9, 25, 26, and 13 (FEAT-005).
 *
 * The name is trimmed before it is stored, must carry at least one visible character, stays within
 * the schema's 60-character bound, and never repeats another group the owner has. The editor runs
 * this for its inline state and the server action runs it again before the write, so a client that
 * skips the form cannot create the state the screen forbids.
 */

export const GROUP_NAME_MAX_LENGTH = 60;

export interface GroupNameSource {
  readonly id: string;
  readonly name: string;
}

export type GroupNameIssue =
  | { readonly kind: "empty" }
  | { readonly kind: "too_long" }
  | { readonly kind: "duplicate"; readonly name: string };

/** The value written to FriendGroup.name: surrounding whitespace is never part of the label. */
export function normalizeGroupName(raw: string): string {
  return raw.trim();
}

function fold(name: string): string {
  return normalizeGroupName(name).toLowerCase();
}

/**
 * The first reason a name cannot be saved, or null when it can. `excludeId` lets a rename keep the
 * group's own name while still rejecting every sibling's.
 */
export function groupNameIssue(
  raw: string,
  existing: readonly GroupNameSource[],
  excludeId?: string,
): GroupNameIssue | null {
  const name = normalizeGroupName(raw);
  if (name.length === 0) return { kind: "empty" };
  if (name.length > GROUP_NAME_MAX_LENGTH) return { kind: "too_long" };

  const folded = fold(name);
  const duplicate = existing.find(
    (group) => group.id !== excludeId && fold(group.name) === folded,
  );
  return duplicate === undefined
    ? null
    : { kind: "duplicate", name: normalizeGroupName(duplicate.name) };
}
