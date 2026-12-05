import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/policy_api.dart';
import '../data/policy_cache.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';

/// The composed Policy read (Screen 12): the owner's rules and the names their
/// scopes resolve to.
///
/// [failed] is true when the rule read failed and cached rows are on screen; the
/// screen keeps its inline error and retry while the rules stay visible
/// (Screen 12 Error state). [offline] is true when the content comes from the
/// cache and editing is disabled (Screen 12 Offline state).
class PolicyData {
  const PolicyData({
    required this.rules,
    required this.scopes,
    required this.failed,
    required this.offline,
  });

  final List<PolicyRule> rules;
  final PolicyScopes scopes;
  final bool failed;
  final bool offline;
}

class PolicyController extends AsyncNotifier<PolicyData> {
  @override
  Future<PolicyData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the owner changes so a second account never sees the previous
    // owner's cached rules.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<PolicyData> _load({required bool online}) async {
    final cache = ref.read(policyCacheProvider);

    if (!online) {
      final rules = await cache.readRules();
      final scopes = await cache.readScopes();
      return PolicyData(
        rules: rules?.items ?? const [],
        scopes: scopes ?? const PolicyScopes(),
        failed: false,
        offline: true,
      );
    }

    final api = ref.read(policyApiProvider);
    final rulesFuture = _loadRules(api, cache);
    final scopesFuture = _loadScopes(api, cache);
    final rules = await rulesFuture;
    final scopes = await scopesFuture;

    return PolicyData(
      rules: rules.value?.items ?? const [],
      scopes: scopes.value ?? const PolicyScopes(),
      failed: rules.failed,
      offline: false,
    );
  }

  Future<_Section<PolicyRulePage>> _loadRules(
    PolicyApi api,
    PolicyCache cache,
  ) async {
    try {
      final page = await api.listRules();
      await cache.writeRules(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readRules(), failed: true);
    }
  }

  Future<_Section<PolicyScopes>> _loadScopes(
    PolicyApi api,
    PolicyCache cache,
  ) async {
    try {
      final scopes = await api.loadScopes();
      await cache.writeScopes(scopes);
      return _Section(value: scopes, failed: false);
    } on ApiException {
      return _Section(value: await cache.readScopes(), failed: true);
    }
  }

  /// Reloads the whole screen after a failed rule read (Screen 12 retry).
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }
}

class _Section<T> {
  const _Section({required this.value, required this.failed});

  final T? value;
  final bool failed;
}

final policyControllerProvider =
    AsyncNotifierProvider<PolicyController, PolicyData>(
      PolicyController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
