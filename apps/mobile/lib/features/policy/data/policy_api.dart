import '../../../core/api/api_client.dart';
import 'policy_models.dart';

/// The Screen 12 and 13 slice of C-001: the owner's rules and the friendship
/// and group names a rule scope resolves to (FEAT-005).
///
/// Every call goes through [ApiClient], so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place. EVT-027 is emitted by
/// the client after a write lands; this repository only performs the request.
class PolicyApi {
  const PolicyApi(this._client);

  final ApiClient _client;

  /// Lists the owner's rules, including the seeded defaults
  /// (`GET /v1/policy-rules`, Screen 12).
  Future<PolicyRulePage> listRules({int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/policy-rules',
      query: {'limit': '$limit'},
    );
    return PolicyRulePage.fromJson(decoded);
  }

  /// Reads one rule (`GET /v1/policy-rules/{ruleId}`, Screen 13).
  Future<PolicyRule> getRule(String ruleId) async {
    final decoded = await _client.getJson(
      '/v1/policy-rules/${Uri.encodeComponent(ruleId)}',
    );
    return PolicyRule.fromJson(decoded);
  }

  /// Creates a rule (`POST /v1/policy-rules`, Screen 13).
  Future<PolicyRule> createRule(PolicyRuleDraft draft) async {
    final decoded = await _client.postJson(
      '/v1/policy-rules',
      body: draft.toCreateJson(),
    );
    return PolicyRule.fromJson(decoded);
  }

  /// Updates a rule (`PATCH /v1/policy-rules/{ruleId}`, Screen 13).
  Future<PolicyRule> updateRule(PolicyRuleDraft draft) async {
    final decoded = await _client.patchJson(
      '/v1/policy-rules/${Uri.encodeComponent(draft.ruleId!)}',
      body: draft.toUpdateJson(),
    );
    return PolicyRule.fromJson(decoded);
  }

  /// Deletes a rule and restores the broader default
  /// (`DELETE /v1/policy-rules/{ruleId}`, Screen 13).
  Future<void> deleteRule(String ruleId) async {
    await _client.delete('/v1/policy-rules/${Uri.encodeComponent(ruleId)}');
  }

  /// Creates one friend group from the rule editor's New group action
  /// (`POST /v1/friend-groups`, Screen 13 New group).
  ///
  /// Screen 13 offers the action so a rule can scope to a group that does not
  /// exist yet; the returned group is selected immediately.
  Future<PolicyGroup> createGroup(String name) async {
    final decoded = await _client.postJson(
      '/v1/friend-groups',
      body: {'name': name},
    );
    final id = decoded['id'];
    final returned = decoded['name'];
    if (id is! String || returned is! String) {
      throw const FormatException('A group is missing a required field.');
    }
    return PolicyGroup(id: id, name: returned);
  }

  /// Whether a group has at least one member, so Screen 13's summary can
  /// state that a rule scoped to an empty group governs no one yet.
  ///
  /// One row is enough: the state names the empty case only.
  Future<bool> groupHasMembers(String groupId) async {
    final decoded = await _client.getJson(
      '/v1/friend-groups/${Uri.encodeComponent(groupId)}/members',
      query: {'limit': '1'},
    );
    final items = decoded['items'];
    return items is List && items.isNotEmpty;
  }

  /// Loads the accepted friendships and named groups a scope can select
  /// (`GET /v1/friendships`, `GET /v1/friend-groups`).
  ///
  /// A failed social-graph read only costs a row its name; it never blocks the
  /// rule list, so each section degrades on its own.
  Future<PolicyScopes> loadScopes() async {
    final loaded = await Future.wait([_loadFriendships(), _loadGroups()]);
    return PolicyScopes(friendships: loaded[0], groups: loaded[1]);
  }

  Future<Map<String, String>> _loadFriendships() async {
    try {
      final decoded = await _client.getJson(
        '/v1/friendships',
        query: {'status': 'accepted', 'limit': '100'},
      );
      final items = decoded['items'];
      if (items is! List) {
        return const {};
      }
      final names = <String, String>{};
      for (final item in items) {
        if (item is! Map) {
          continue;
        }
        final friendship = item['friendship'];
        final counterpart = item['counterpart'];
        if (friendship is! Map || counterpart is! Map) {
          continue;
        }
        final id = friendship['id'];
        final name = counterpart['displayName'];
        if (id is String && name is String) {
          names[id] = name;
        }
      }
      return names;
    } catch (_) {
      return const {};
    }
  }

  Future<Map<String, String>> _loadGroups() async {
    try {
      final decoded = await _client.getJson(
        '/v1/friend-groups',
        query: {'limit': '100'},
      );
      final items = decoded['items'];
      if (items is! List) {
        return const {};
      }
      final names = <String, String>{};
      for (final item in items) {
        if (item is! Map) {
          continue;
        }
        final id = item['id'];
        final name = item['name'];
        if (id is String && name is String) {
          names[id] = name;
        }
      }
      return names;
    } catch (_) {
      return const {};
    }
  }
}
