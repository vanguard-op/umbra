import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/policy_api.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';
import 'policy_controller.dart';

/// The loaded inputs Screen 13 composes: the rule being edited, the sibling
/// rules the conflict notice compares against, the scope options, and the
/// owner's zone for the quiet-hours note.
class RuleEditorData {
  const RuleEditorData({
    this.rule,
    this.rules = const [],
    this.scopes = const PolicyScopes(),
    this.timeZone = 'Etc/UTC',
    this.missing = false,
    this.failed = false,
  });

  /// Null for a new rule.
  final PolicyRule? rule;
  final List<PolicyRule> rules;
  final PolicyScopes scopes;
  final String timeZone;

  /// The identifier no longer names a rule the owner can see.
  final bool missing;

  /// The rule read failed for a transient reason.
  final bool failed;
}

/// The three outcomes a rule write maps to a screen state.
enum RuleWriteStatus { success, conflict, failure }

class RuleWriteResult {
  const RuleWriteResult._(this.status, {this.rule, this.failure});

  factory RuleWriteResult.success(PolicyRule rule) =>
      RuleWriteResult._(RuleWriteStatus.success, rule: rule);

  factory RuleWriteResult.conflict() =>
      const RuleWriteResult._(RuleWriteStatus.conflict);

  factory RuleWriteResult.failure(ApiFailure failure) =>
      RuleWriteResult._(RuleWriteStatus.failure, failure: failure);

  final RuleWriteStatus status;
  final PolicyRule? rule;
  final ApiFailure? failure;
}

/// Screen 13's read and writes (FEAT-005, C-001).
///
/// The screen owns the fields being typed; this controller owns the rule read,
/// the save and delete calls, the conflict signal, and EVT-027. One instance
/// exists per route, and `ruleId` is the literal `new` for a fresh rule.
class RuleEditorController extends AsyncNotifier<RuleEditorData> {
  RuleEditorController(this.ruleId);

  static const newRuleId = 'new';

  final String ruleId;

  bool get isNew => ruleId == newRuleId;

  @override
  Future<RuleEditorData> build() async {
    ref.watch(policyTimeZoneProvider);
    final api = ref.read(policyApiProvider);

    var missing = false;
    var failed = false;
    PolicyRule? rule;

    if (!isNew) {
      try {
        rule = await api.getRule(ruleId);
      } on ApiException catch (error) {
        if (error.failure is NotFoundFailure) {
          missing = true;
        } else {
          failed = true;
        }
      }
    }

    final rulesFuture = _siblingRules(api);
    final scopesFuture = _scopes(api);
    final rules = await rulesFuture;
    final scopes = await scopesFuture;

    return RuleEditorData(
      rule: rule,
      rules: rules,
      scopes: scopes,
      timeZone: ref.read(policyTimeZoneProvider),
      missing: missing,
      failed: failed,
    );
  }

  Future<List<PolicyRule>> _siblingRules(PolicyApi api) async {
    try {
      return (await api.listRules()).items;
    } on ApiException {
      // The conflict notice and the default scope list degrade to the rule
      // being edited; the write itself still works.
      return const [];
    }
  }

  Future<PolicyScopes> _scopes(PolicyApi api) async {
    try {
      return await api.loadScopes();
    } on ApiException {
      return const PolicyScopes();
    }
  }

  /// Creates or updates the draft and emits EVT-027 only after the server
  /// accepts it (FEAT-005, `docs/Umbra/analytics.md`).
  Future<RuleWriteResult> save(PolicyRuleDraft draft) async {
    final api = ref.read(policyApiProvider);
    try {
      final saved = draft.isNew
          ? await api.createRule(draft)
          : await api.updateRule(draft);
      _emitChanged(saved);
      ref.invalidate(policyControllerProvider);
      return RuleWriteResult.success(saved);
    } on ApiException catch (error) {
      if (error.failure is ConflictFailure) {
        return RuleWriteResult.conflict();
      }
      return RuleWriteResult.failure(error.failure);
    }
  }

  /// Deletes the rule and restores the broader default (Screen 13).
  Future<RuleWriteResult> delete(PolicyRule rule) async {
    try {
      await ref.read(policyApiProvider).deleteRule(rule.id);
      _emitChanged(rule);
      ref.invalidate(policyControllerProvider);
      return RuleWriteResult.success(rule);
    } on ApiException catch (error) {
      return RuleWriteResult.failure(error.failure);
    }
  }

  void _emitChanged(PolicyRule rule) {
    ref
        .read(telemetryClientProvider)
        .track(
          TelemetryEvents.policyRuleChanged,
          // EVT-027 carries the rule's category, decision, and scope only.
          properties: {
            'actionCategory': rule.actionCategory,
            'decision': rule.decision,
            'scopeType': rule.scopeType,
          },
        );
  }
}

/// One editor instance per route; `new` opens a fresh rule (Screen 13).
final ruleEditorControllerProvider = AsyncNotifierProvider.autoDispose
    .family<RuleEditorController, RuleEditorData, String>(
      RuleEditorController.new,
      retry: (retryCount, error) => null,
    );
