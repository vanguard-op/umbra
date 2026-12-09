import '../../../l10n/app_localizations.dart';

/// The declared bound on a group label (`docs/Umbra/schema.md` FriendGroup.name,
/// FEAT-005).
const friendGroupNameMaxLength = 60;

/// Why a typed group name cannot be saved (Screens 13, 25, and 26).
enum GroupNameProblem { none, empty, tooLong, duplicate }

/// A validated group name: the problem, and the colliding label when another
/// group owns the same name.
class GroupNameCheck {
  const GroupNameCheck(this.problem, {this.duplicateName});

  const GroupNameCheck.valid() : this(GroupNameProblem.none);

  final GroupNameProblem problem;
  final String? duplicateName;

  bool get isValid => problem == GroupNameProblem.none;
}

/// Validates a typed name against the empty, length, and duplicate rules
/// FEAT-005 declares.
///
/// [takenNames] is every other group's label; the group being renamed leaves
/// its own name out. The comparison trims surrounding whitespace and ignores
/// case, because the server trims the name before it stores it.
GroupNameCheck checkGroupName(
  String raw, {
  Iterable<String> takenNames = const [],
}) {
  final name = raw.trim();
  if (name.isEmpty) {
    return const GroupNameCheck(GroupNameProblem.empty);
  }
  if (name.length > friendGroupNameMaxLength) {
    return const GroupNameCheck(GroupNameProblem.tooLong);
  }
  final folded = name.toLowerCase();
  for (final taken in takenNames) {
    if (taken.trim().toLowerCase() == folded) {
      return GroupNameCheck(GroupNameProblem.duplicate, duplicateName: taken);
    }
  }
  return const GroupNameCheck.valid();
}

/// The inline error for a name the owner cannot save, or null while it is
/// acceptable.
String? groupNameErrorText(AppLocalizations l10n, GroupNameCheck check) {
  return switch (check.problem) {
    GroupNameProblem.none => null,
    GroupNameProblem.empty => l10n.friendGroupsNameEmpty,
    GroupNameProblem.tooLong => l10n.friendGroupsNameTooLong,
    GroupNameProblem.duplicate => l10n.friendGroupsNameDuplicate(
      check.duplicateName ?? '',
    ),
  };
}

/// The member count a group row shows (Screens 9 and 25).
String groupMemberCountLabel(AppLocalizations l10n, int count) => count == 0
    ? l10n.friendGroupsNoMembers
    : l10n.friendGroupsMemberCount(count);
