import 'package:freezed_annotation/freezed_annotation.dart';

part 'policy_models.freezed.dart';
part 'policy_models.g.dart';

/// One owner rule that maps an action category and scope to a decision
/// (`docs/Umbra/schema.md` PolicyRule, C-001, Screens 12 and 13).
///
/// Optional properties are absent when the rule carries none; `spendLimitCents`
/// is also absent after the owner clears a saved ceiling (C-001 revision 9).
@freezed
abstract class PolicyRule with _$PolicyRule {
  const factory PolicyRule({
    required String id,
    required String userId,
    required String scopeType,
    String? scopeId,
    required String actionCategory,
    required String decision,
    int? spendLimitCents,
    String? quietStart,
    String? quietEnd,
    int? approvalWindowMinutes,
    required DateTime createdAt,
    required DateTime updatedAt,
  }) = _PolicyRule;

  factory PolicyRule.fromJson(Map<String, Object?> json) =>
      _$PolicyRuleFromJson(json);
}

/// A cursor page of the owner's rules, including the seeded defaults
/// (C-001 PolicyRulePage).
@freezed
abstract class PolicyRulePage with _$PolicyRulePage {
  const factory PolicyRulePage({
    required List<PolicyRule> items,
    String? nextCursor,
  }) = _PolicyRulePage;

  factory PolicyRulePage.fromJson(Map<String, Object?> json) =>
      _$PolicyRulePageFromJson(json);
}

/// One validated editor submission (Screen 13).
///
/// Create and update bodies differ in how they clear a saved value: a new rule
/// simply omits it, while an update that empties a saved spend limit sends an
/// explicit null (C-001 revision 9) and an update that empties a saved quiet
/// window sends the equal pair FEAT-005 defines as "no window".
class PolicyRuleDraft {
  const PolicyRuleDraft({
    this.ruleId,
    required this.scopeType,
    this.scopeId,
    required this.actionCategory,
    required this.decision,
    this.spendLimitCents,
    this.quietStart,
    this.quietEnd,
    this.clearSpendLimit = false,
    this.clearQuietWindow = false,
  });

  /// Null creates a rule; an identifier updates it.
  final String? ruleId;
  final String scopeType;
  final String? scopeId;
  final String actionCategory;
  final String decision;
  final int? spendLimitCents;
  final String? quietStart;
  final String? quietEnd;
  final bool clearSpendLimit;
  final bool clearQuietWindow;

  bool get isNew => ruleId == null;
  bool get isScoped => scopeType == 'relationship' || scopeType == 'group';

  Map<String, Object?> toCreateJson() => {
    'scopeType': scopeType,
    if (isScoped && scopeId != null) 'scopeId': scopeId,
    'actionCategory': actionCategory,
    'decision': decision,
    if (spendLimitCents != null) 'spendLimitCents': spendLimitCents,
    if (quietStart != null && quietEnd != null) ...{
      'quietStart': quietStart,
      'quietEnd': quietEnd,
    },
  };

  Map<String, Object?> toUpdateJson() {
    final clearingWindow = quietStart == null && quietEnd == null;
    return {
      'scopeType': scopeType,
      if (isScoped && scopeId != null) 'scopeId': scopeId,
      'actionCategory': actionCategory,
      'decision': decision,
      if (spendLimitCents != null)
        'spendLimitCents': spendLimitCents
      else if (clearSpendLimit)
        'spendLimitCents': null,
      if (clearingWindow)
        ...(clearQuietWindow
            ? const {'quietStart': '00:00', 'quietEnd': '00:00'}
            : const {})
      else if (quietStart != null && quietEnd != null) ...{
        'quietStart': quietStart,
        'quietEnd': quietEnd,
      },
    };
  }
}

/// A group created from the Screen 13 New group action, with the identifier
/// the editor selects as the new scope.
@immutable
class PolicyGroup {
  const PolicyGroup({required this.id, required this.name});

  final String id;
  final String name;
}

/// The friendship and group identifiers a rule row names.
///
/// The contract projects the social graph as two lists; this value keeps the
/// identifier-to-name lookup the row summaries and the scope select need, and
/// it caches as one snapshot for the Offline state.
class PolicyScopes {
  const PolicyScopes({this.friendships = const {}, this.groups = const {}});

  /// Friendship identifier to the other owner's display name.
  final Map<String, String> friendships;

  /// Friend group identifier to its owner-chosen name.
  final Map<String, String> groups;

  bool get isEmpty => friendships.isEmpty && groups.isEmpty;

  Map<String, Object?> toJson() => {
    'friendships': friendships,
    'groups': groups,
  };

  static PolicyScopes fromJson(Map<String, Object?> json) {
    Map<String, String> read(String key) {
      final raw = json[key];
      if (raw is! Map) {
        return const {};
      }
      return {
        for (final entry in raw.entries)
          if (entry.key is String && entry.value is String)
            entry.key as String: entry.value as String,
      };
    }

    return PolicyScopes(
      friendships: read('friendships'),
      groups: read('groups'),
    );
  }
}
