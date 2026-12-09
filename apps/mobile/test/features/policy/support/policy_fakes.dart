import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/policy/data/policy_api.dart';
import 'package:umbra/features/policy/data/policy_cache.dart';
import 'package:umbra/features/policy/data/policy_models.dart';

final policyTestNow = DateTime.utc(2026, 12, 5, 12);

PolicyRule policyRule(
  String id, {
  String scopeType = 'global',
  String? scopeId,
  String actionCategory = 'messaging',
  String decision = 'allow',
  int? spendLimitCents,
  String? quietStart,
  String? quietEnd,
}) {
  return PolicyRule(
    id: id,
    userId: 'user-1',
    scopeType: scopeType,
    scopeId: scopeId,
    actionCategory: actionCategory,
    decision: decision,
    spendLimitCents: spendLimitCents,
    quietStart: quietStart,
    quietEnd: quietEnd,
    approvalWindowMinutes: 1440,
    createdAt: policyTestNow,
    updatedAt: policyTestNow,
  );
}

PolicyScopes policyScopes({
  Map<String, String> friendships = const {},
  Map<String, String> groups = const {},
}) {
  return PolicyScopes(friendships: friendships, groups: groups);
}

/// A scripted C-001 policy API with no network.
class FakePolicyApi implements PolicyApi {
  FakePolicyApi({
    List<PolicyRule>? rules,
    PolicyScopes? scopes,
    this.listFailure,
    this.getFailure,
    this.writeFailure,
    this.deleteFailure,
    this.groupCreateFailure,
    this.nonEmptyGroups = const {},
  }) : rules = rules ?? [],
       scopes = scopes ?? const PolicyScopes();

  List<PolicyRule> rules;
  PolicyScopes scopes;
  ApiFailure? listFailure;
  ApiFailure? getFailure;
  ApiFailure? writeFailure;
  ApiFailure? deleteFailure;
  ApiFailure? groupCreateFailure;
  Set<String> nonEmptyGroups;
  final List<String> createdGroupNames = [];

  int listCalls = 0;
  int getCalls = 0;
  int createCalls = 0;
  int updateCalls = 0;
  int deleteCalls = 0;

  final List<PolicyRuleDraft> createdDrafts = [];
  final List<PolicyRuleDraft> updatedDrafts = [];
  final List<String> deletedIds = [];

  @override
  Future<PolicyRulePage> listRules({int limit = 100}) async {
    listCalls++;
    if (listFailure != null) {
      throw ApiException(listFailure!);
    }
    return PolicyRulePage(items: List.of(rules), nextCursor: null);
  }

  @override
  Future<PolicyRule> getRule(String ruleId) async {
    getCalls++;
    if (getFailure != null) {
      throw ApiException(getFailure!);
    }
    for (final rule in rules) {
      if (rule.id == ruleId) {
        return rule;
      }
    }
    throw const ApiException(NotFoundFailure());
  }

  @override
  Future<PolicyRule> createRule(PolicyRuleDraft draft) async {
    createCalls++;
    createdDrafts.add(draft);
    if (writeFailure != null) {
      throw ApiException(writeFailure!);
    }
    final created = _applied('rule-new', null, draft);
    rules = [...rules, created];
    return created;
  }

  @override
  Future<PolicyRule> updateRule(PolicyRuleDraft draft) async {
    updateCalls++;
    updatedDrafts.add(draft);
    if (writeFailure != null) {
      throw ApiException(writeFailure!);
    }
    final existing = rules.firstWhere(
      (rule) => rule.id == draft.ruleId,
      orElse: () => throw const ApiException(NotFoundFailure()),
    );
    final updated = _applied(existing.id, existing, draft);
    rules = [
      for (final rule in rules)
        if (rule.id == updated.id) updated else rule,
    ];
    return updated;
  }

  @override
  Future<void> deleteRule(String ruleId) async {
    deleteCalls++;
    deletedIds.add(ruleId);
    if (deleteFailure != null) {
      throw ApiException(deleteFailure!);
    }
    rules = [
      for (final rule in rules)
        if (rule.id != ruleId) rule,
    ];
  }

  @override
  Future<bool> groupHasMembers(String groupId) async =>
      nonEmptyGroups.contains(groupId);

  @override
  Future<PolicyGroup> createGroup(String name) async {
    createdGroupNames.add(name);
    if (groupCreateFailure != null) {
      throw ApiException(groupCreateFailure!);
    }
    final group = PolicyGroup(
      id: 'group-${createdGroupNames.length}',
      name: name.trim(),
    );
    scopes = PolicyScopes(
      friendships: scopes.friendships,
      groups: {...scopes.groups, group.id: group.name},
    );
    return group;
  }

  @override
  Future<PolicyScopes> loadScopes() async => scopes;

  PolicyRule _applied(String id, PolicyRule? existing, PolicyRuleDraft draft) {
    final quietCleared = draft.clearQuietWindow;
    return PolicyRule(
      id: id,
      userId: 'user-1',
      scopeType: draft.scopeType,
      scopeId: draft.scopeId,
      actionCategory: draft.actionCategory,
      decision: draft.decision,
      spendLimitCents: draft.clearSpendLimit
          ? null
          : (draft.spendLimitCents ?? existing?.spendLimitCents),
      quietStart: quietCleared
          ? '00:00'
          : (draft.quietStart ?? existing?.quietStart),
      quietEnd: quietCleared ? '00:00' : (draft.quietEnd ?? existing?.quietEnd),
      approvalWindowMinutes: existing?.approvalWindowMinutes ?? 1440,
      createdAt: existing?.createdAt ?? policyTestNow,
      updatedAt: policyTestNow,
    );
  }
}

/// An in-memory policy cache so a widget test never touches preferences.
class FakePolicyCache implements PolicyCache {
  FakePolicyCache({this.rules, this.scopes});

  PolicyRulePage? rules;
  PolicyScopes? scopes;

  @override
  Future<PolicyRulePage?> readRules() async => rules;

  @override
  Future<void> writeRules(PolicyRulePage page) async {
    rules = page;
  }

  @override
  Future<PolicyScopes?> readScopes() async => scopes;

  @override
  Future<void> writeScopes(PolicyScopes value) async {
    scopes = value;
  }
}
