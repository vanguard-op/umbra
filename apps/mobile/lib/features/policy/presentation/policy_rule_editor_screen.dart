import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/rule_editor_controller.dart';
import '../data/policy_format.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';
import '../policy_routes.dart';
import 'policy_labels.dart';

/// Screen 13: Policy Rule Editor (FEAT-005, EVT-027).
///
/// The decision control and the live summary beneath it own the first view.
/// Scope, category, spend, and quiet hours stay quieter; the quiet note and the
/// field errors are derived from the whole pair, so the four declared quiet
/// states cannot drift apart.
class PolicyRuleEditorScreen extends ConsumerWidget {
  const PolicyRuleEditorScreen({super.key, required this.ruleId});

  final String ruleId;

  bool get _isNew => ruleId == RuleEditorController.newRuleId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(ruleEditorControllerProvider(ruleId));

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: l10n.ruleEditorBackPolicy,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => _back(context),
        ),
        title: Text(
          _isNew ? l10n.ruleEditorNewTitle : l10n.ruleEditorEditTitle,
        ),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(
              maxWidth:
                  umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width) ==
                      UmbraDeviceClass.mobile
                  ? double.infinity
                  : context.umbraSpace.space8 * 12,
            ),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => const _EditorSkeleton(),
              error: (error, stack) => _EditorFailure(
                message: l10n.ruleEditorLoadError,
                onRetry: () =>
                    ref.invalidate(ruleEditorControllerProvider(ruleId)),
                onBack: () => context.go(PolicyRoutes.policy),
                backLabel: l10n.ruleEditorBackPolicy,
                retryLabel: l10n.retryLabel,
              ),
              data: (value) {
                if (value.missing) {
                  return _EditorFailure(
                    message: l10n.ruleEditorMissingTitle,
                    body: l10n.ruleEditorMissingBody,
                    onRetry: null,
                    onBack: () => context.go(PolicyRoutes.policy),
                    backLabel: l10n.ruleEditorBackPolicy,
                    retryLabel: l10n.retryLabel,
                  );
                }
                if (value.failed) {
                  return _EditorFailure(
                    message: l10n.ruleEditorLoadError,
                    onRetry: () =>
                        ref.invalidate(ruleEditorControllerProvider(ruleId)),
                    onBack: () => context.go(PolicyRoutes.policy),
                    backLabel: l10n.ruleEditorBackPolicy,
                    retryLabel: l10n.retryLabel,
                  );
                }
                return _RuleEditorForm(
                  key: ValueKey(ruleId),
                  ruleId: ruleId,
                  data: value,
                );
              },
            ),
          ),
        ),
      ),
    );
  }

  void _back(BuildContext context) {
    if (context.canPop()) {
      context.pop();
      return;
    }
    context.go(PolicyRoutes.policy);
  }
}

class _RuleEditorForm extends ConsumerStatefulWidget {
  const _RuleEditorForm({super.key, required this.ruleId, required this.data});

  final String ruleId;
  final RuleEditorData data;

  @override
  ConsumerState<_RuleEditorForm> createState() => _RuleEditorFormState();
}

class _RuleEditorFormState extends ConsumerState<_RuleEditorForm> {
  late String _scopeSelection;
  late String _category;
  late String _decision;
  late final TextEditingController _spend;
  late final TextEditingController _quietStart;
  late final TextEditingController _quietEnd;

  late final bool _hadSpendLimit;
  late final bool _hadQuietWindow;

  bool _saving = false;
  bool _deleting = false;
  bool _conflictOnSave = false;
  ApiFailure? _failure;

  PolicyRule? get _rule => widget.data.rule;
  bool get _isNew => widget.ruleId == RuleEditorController.newRuleId;

  @override
  void initState() {
    super.initState();
    final rule = _rule;
    _scopeSelection = _scopeValue(rule);
    _category = rule?.actionCategory ?? '';
    _decision = rule?.decision ?? 'ask';
    _spend = TextEditingController(
      text: rule?.spendLimitCents == null ? '' : '${rule!.spendLimitCents}',
    );
    _quietStart = TextEditingController(text: rule?.quietStart ?? '');
    _quietEnd = TextEditingController(text: rule?.quietEnd ?? '');
    _hadSpendLimit = rule?.spendLimitCents != null;
    _hadQuietWindow = rule?.quietStart != null || rule?.quietEnd != null;
  }

  @override
  void dispose() {
    _spend.dispose();
    _quietStart.dispose();
    _quietEnd.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final horizontal =
        umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width) ==
            UmbraDeviceClass.mobile
        ? space.space5
        : space.space6;

    final scope = _parseScope(_scopeSelection);
    final quiet = classifyQuietWindow(_quietStart.text, _quietEnd.text);
    final spend = _spendValue();
    final spendInvalid = _spendInvalid();
    final scopeMissing =
        (scope.type == 'relationship' || scope.type == 'group') &&
        (scope.id == null || scope.id!.isEmpty);
    final categoryMissing = _category.isEmpty;
    final canSave =
        !categoryMissing &&
        !scopeMissing &&
        !spendInvalid &&
        quiet.isValid &&
        !_saving &&
        !_deleting;

    final conflict = categoryMissing
        ? null
        : moreSpecificRule(
            widget.data.rules,
            currentId: _rule?.id ?? '',
            scopeType: scope.type,
            actionCategory: _category,
          );

    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.ruleEditorIntro,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          if (conflict != null) ...[
            SizedBox(height: space.space4),
            _WarningNotice(
              title: l10n.ruleEditorConflictTitle,
              body: l10n.ruleEditorConflictBody(
                policyScopeLabel(l10n, conflict, widget.data.scopes),
                policyCategoryLabel(l10n, conflict.actionCategory),
              ),
            ),
          ],
          SizedBox(height: space.space5),
          _ScopeField(
            value: _scopeSelection,
            rule: _rule,
            scopes: widget.data.scopes,
            onChanged: _saving
                ? null
                : (value) => setState(() {
                    _scopeSelection = value;
                    _conflictOnSave = false;
                  }),
          ),
          SizedBox(height: space.space4),
          _CategoryField(
            value: _category,
            onChanged: _saving
                ? null
                : (value) => setState(() {
                    _category = value;
                    _conflictOnSave = false;
                  }),
          ),
          SizedBox(height: space.space5),
          _DecisionControl(
            value: _decision,
            onChanged: _saving
                ? null
                : (value) => setState(() => _decision = value),
          ),
          SizedBox(height: space.space4),
          _SummaryCard(
            summary: _summary(l10n, scope, quiet, spend, spendInvalid),
          ),
          SizedBox(height: space.space5),
          TextField(
            key: const ValueKey('rule-editor-spend'),
            controller: _spend,
            enabled: !_saving && !_deleting,
            keyboardType: TextInputType.number,
            onChanged: (_) => setState(() => _conflictOnSave = false),
            decoration: InputDecoration(
              labelText: l10n.ruleEditorSpendLabel,
              hintText: _hadSpendLimit && _spend.text.trim().isEmpty
                  ? l10n.ruleEditorSpendRemoveHint
                  : l10n.ruleEditorSpendHint,
              helperText: l10n.ruleEditorSpendHint,
              helperMaxLines: 2,
              errorText: spendInvalid ? l10n.ruleEditorSpendError : null,
            ),
          ),
          SizedBox(height: space.space5),
          _QuietHours(
            start: _quietStart,
            end: _quietEnd,
            quiet: quiet,
            timeZone: widget.data.timeZone,
            enabled: !_saving && !_deleting,
            onChanged: () => setState(() => _conflictOnSave = false),
          ),
          if (_conflictOnSave) ...[
            SizedBox(height: space.space4),
            _WarningNotice(
              title: l10n.ruleEditorConflictOnSaveTitle,
              body: l10n.ruleEditorConflictOnSaveBody,
            ),
          ],
          if (_failure != null) ...[
            SizedBox(height: space.space4),
            UmbraInlineError(
              message: l10n.ruleEditorSaveError,
              retryLabel: l10n.retryLabel,
              onRetry: _save,
            ),
          ],
          SizedBox(height: space.space5),
          Wrap(
            spacing: space.space3,
            runSpacing: space.space2,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilledButton(
                key: const ValueKey('rule-editor-save'),
                onPressed: canSave ? _save : null,
                child: _saving
                    ? SizedBox(
                        width: tokens.sizing.iconSm,
                        height: tokens.sizing.iconSm,
                        child: const CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(l10n.ruleEditorSave),
              ),
              if (!_isNew)
                OutlinedButton(
                  onPressed: _saving || _deleting ? null : _openDelete,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: colors.crimson700,
                    side: BorderSide(color: colors.crimson700),
                  ),
                  child: Text(l10n.ruleEditorDelete),
                ),
            ],
          ),
        ],
      ),
    );
  }

  String _scopeValue(PolicyRule? rule) {
    if (rule == null) {
      return 'global';
    }
    if (rule.scopeType == 'global') {
      return 'global';
    }
    if (rule.scopeType == 'category') {
      return 'category';
    }
    return '${rule.scopeType}:${rule.scopeId ?? ''}';
  }

  ({String type, String? id}) _parseScope(String value) {
    if (value == 'global') {
      return (type: 'global', id: null);
    }
    if (value == 'category') {
      return (type: 'category', id: null);
    }
    final parts = value.split(':');
    final type = parts.first == 'group' ? 'group' : 'relationship';
    return (
      type: type,
      id: parts.length > 1 && parts[1].isNotEmpty ? parts[1] : null,
    );
  }

  int? _spendValue() {
    final text = _spend.text.trim();
    if (text.isEmpty) {
      return null;
    }
    return int.tryParse(text);
  }

  bool _spendInvalid() {
    final text = _spend.text.trim();
    if (text.isEmpty) {
      return false;
    }
    final value = int.tryParse(text);
    return value == null || value < 0;
  }

  String _scopeSummary(
    AppLocalizations l10n,
    ({String type, String? id}) scope,
  ) {
    if (scope.type == 'global') {
      return l10n.ruleEditorSummaryScopeGlobal;
    }
    if (scope.type == 'category') {
      return l10n.ruleEditorSummaryScopeCategory(
        _category.isEmpty
            ? l10n.ruleEditorCategoryPlaceholder
            : policyCategoryLabel(l10n, _category),
      );
    }
    final id = scope.id;
    final name = id == null
        ? l10n.ruleEditorScopeRemoved
        : (scope.type == 'group'
                  ? widget.data.scopes.groups[id]
                  : widget.data.scopes.friendships[id]) ??
              l10n.ruleEditorScopeRemoved;
    return scope.type == 'group'
        ? l10n.ruleEditorSummaryScopeGroup(name)
        : l10n.ruleEditorSummaryScopeFriend(name);
  }

  String _summary(
    AppLocalizations l10n,
    ({String type, String? id}) scope,
    QuietWindow quiet,
    int? spend,
    bool spendInvalid,
  ) {
    if (_category.isEmpty) {
      return l10n.ruleEditorSummaryChoose;
    }
    final parts = <String>[
      _scopeSummary(l10n, scope),
      l10n.ruleEditorSummaryDecision(
        policyDecisionLabel(l10n, _decision),
        policyCategoryLabel(l10n, _category),
      ),
      if (spend != null && !spendInvalid)
        l10n.ruleEditorSummarySpend(
          formatSpend(spend, ref.read(policyLocaleProvider)),
        ),
      if (quiet.window != null)
        l10n.ruleEditorSummaryQuiet(quiet.window!)
      else if (!quiet.isValid)
        l10n.ruleEditorSummaryQuietInvalid
      else
        l10n.ruleEditorSummaryNoQuiet,
    ];
    return parts.join(' · ');
  }

  Future<void> _save() async {
    if (_saving) {
      return;
    }
    final scope = _parseScope(_scopeSelection);
    final quiet = classifyQuietWindow(_quietStart.text, _quietEnd.text);
    if (_category.isEmpty ||
        !quiet.isValid ||
        _spendInvalid() ||
        ((scope.type == 'relationship' || scope.type == 'group') &&
            (scope.id == null || scope.id!.isEmpty))) {
      return;
    }

    setState(() {
      _saving = true;
      _failure = null;
      _conflictOnSave = false;
    });

    final quietSet = quiet.state != QuietState.notSet;
    final draft = PolicyRuleDraft(
      ruleId: _isNew ? null : widget.ruleId,
      scopeType: scope.type,
      scopeId: scope.id,
      actionCategory: _category,
      decision: _decision,
      spendLimitCents: _spendValue(),
      quietStart: quietSet ? _quietStart.text.trim() : null,
      quietEnd: quietSet ? _quietEnd.text.trim() : null,
      clearSpendLimit: _spendValue() == null && _hadSpendLimit,
      clearQuietWindow: !quietSet && _hadQuietWindow,
    );

    final result = await ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .save(draft);
    if (!mounted) {
      return;
    }
    switch (result.status) {
      case RuleWriteStatus.success:
        context.go(PolicyRoutes.policy);
      case RuleWriteStatus.conflict:
        setState(() {
          _saving = false;
          _conflictOnSave = true;
        });
      case RuleWriteStatus.failure:
        setState(() {
          _saving = false;
          _failure = result.failure;
        });
    }
  }

  Future<void> _openDelete() async {
    final rule = _rule;
    if (rule == null) {
      return;
    }
    final deleted = await showDialog<bool>(
      context: context,
      builder: (context) => _DeleteRuleDialog(
        scopeLabel: policyScopeLabel(
          AppLocalizations.of(context),
          rule,
          widget.data.scopes,
        ),
        categoryLabel: policyCategoryLabel(
          AppLocalizations.of(context),
          rule.actionCategory,
        ),
        onConfirm: () => _delete(rule),
      ),
    );
    if (deleted == true && mounted) {
      context.go(PolicyRoutes.policy);
    }
  }

  Future<ApiFailure?> _delete(PolicyRule rule) async {
    setState(() => _deleting = true);
    final result = await ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .delete(rule);
    if (!mounted) {
      return result.failure;
    }
    setState(() => _deleting = false);
    return result.failure;
  }
}

class _ScopeField extends StatelessWidget {
  const _ScopeField({
    required this.value,
    required this.rule,
    required this.scopes,
    required this.onChanged,
  });

  final String value;
  final PolicyRule? rule;
  final PolicyScopes scopes;
  final ValueChanged<String>? onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final options = <({String value, String label})>[
      (value: 'global', label: l10n.ruleEditorScopeGlobal),
      if (rule?.scopeType == 'category')
        (value: 'category', label: l10n.ruleEditorScopeCategory),
      for (final entry in scopes.friendships.entries)
        (
          value: 'relationship:${entry.key}',
          label: l10n.ruleEditorScopeFriend(entry.value),
        ),
      for (final entry in scopes.groups.entries)
        (
          value: 'group:${entry.key}',
          label: l10n.ruleEditorScopeGroup(entry.value),
        ),
    ];
    final ruleScopeId = rule?.scopeId;
    if (rule != null &&
        ruleScopeId != null &&
        ((rule!.scopeType == 'relationship' &&
                !scopes.friendships.containsKey(ruleScopeId)) ||
            (rule!.scopeType == 'group' &&
                !scopes.groups.containsKey(ruleScopeId)))) {
      options.add((
        value: '${rule!.scopeType}:$ruleScopeId',
        label: l10n.ruleEditorScopeRemoved,
      ));
    }
    if (!options.any((option) => option.value == value)) {
      options.add((value: value, label: l10n.ruleEditorScopeRemoved));
    }

    return DropdownButtonFormField<String>(
      key: const ValueKey('rule-editor-scope'),
      initialValue: value,
      isExpanded: true,
      decoration: InputDecoration(labelText: l10n.ruleEditorScopeLabel),
      items: [
        for (final option in options)
          DropdownMenuItem(value: option.value, child: Text(option.label)),
      ],
      onChanged: onChanged == null
          ? null
          : (next) {
              if (next != null) {
                onChanged!(next);
              }
            },
    );
  }
}

class _CategoryField extends StatelessWidget {
  const _CategoryField({required this.value, required this.onChanged});

  final String value;
  final ValueChanged<String>? onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return DropdownButtonFormField<String>(
      key: const ValueKey('rule-editor-category'),
      initialValue: value.isEmpty ? null : value,
      isExpanded: true,
      decoration: InputDecoration(
        labelText: l10n.ruleEditorCategoryLabel,
        hintText: l10n.ruleEditorCategoryPlaceholder,
      ),
      items: [
        for (final category in policyCategories)
          DropdownMenuItem(
            value: category,
            child: Text(policyCategoryLabel(l10n, category)),
          ),
      ],
      onChanged: onChanged == null
          ? null
          : (next) {
              if (next != null) {
                onChanged!(next);
              }
            },
    );
  }
}

class _DecisionControl extends StatelessWidget {
  const _DecisionControl({required this.value, required this.onChanged});

  final String value;
  final ValueChanged<String>? onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final options = <({String value, String label, String body})>[
      (
        value: 'allow',
        label: l10n.ruleEditorDecisionAllow,
        body: l10n.ruleEditorDecisionAllowBody,
      ),
      (
        value: 'ask',
        label: l10n.ruleEditorDecisionAsk,
        body: l10n.ruleEditorDecisionAskBody,
      ),
      (
        value: 'block',
        label: l10n.ruleEditorDecisionBlock,
        body: l10n.ruleEditorDecisionBlockBody,
      ),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          l10n.ruleEditorDecisionLegend,
          style: tokens.typography.label.copyWith(
            color: colors.textPrimary,
            fontWeight: FontWeight.w500,
          ),
        ),
        SizedBox(height: space.space2),
        AbsorbPointer(
          absorbing: onChanged == null,
          child: RadioGroup<String>(
            groupValue: value,
            onChanged: (next) {
              if (next != null) {
                onChanged?.call(next);
              }
            },
            child: Column(
              children: [
                for (final option in options) ...[
                  _DecisionTile(
                    option: option,
                    selected: value == option.value,
                  ),
                  if (option.value != options.last.value)
                    SizedBox(height: space.space2),
                ],
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _DecisionTile extends StatelessWidget {
  const _DecisionTile({required this.option, required this.selected});

  final ({String value, String label, String body}) option;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Material(
      key: ValueKey('rule-editor-decision-${option.value}'),
      color: selected ? colors.dusk100 : colors.surface,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        side: BorderSide(color: selected ? colors.dusk500 : colors.border),
      ),
      child: RadioListTile<String>(
        value: option.value,
        contentPadding: EdgeInsets.symmetric(
          horizontal: space.space3,
          vertical: space.space1,
        ),
        controlAffinity: ListTileControlAffinity.leading,
        title: Text(
          option.label,
          style: tokens.typography.label.copyWith(
            color: colors.textPrimary,
            fontWeight: FontWeight.w500,
          ),
        ),
        subtitle: Text(
          option.body,
          style: tokens.typography.caption.copyWith(
            color: colors.textSecondary,
          ),
        ),
      ),
    );
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.summary});

  final String summary;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.dusk100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: colors.dusk300),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.ruleEditorSummaryLabel,
              style: tokens.typography.label.copyWith(
                color: colors.dusk700,
                fontWeight: FontWeight.w500,
              ),
            ),
            SizedBox(height: space.space1),
            Text(
              summary,
              style: tokens.typography.bodyLg.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _QuietHours extends StatelessWidget {
  const _QuietHours({
    required this.start,
    required this.end,
    required this.quiet,
    required this.timeZone,
    required this.enabled,
    required this.onChanged,
  });

  final TextEditingController start;
  final TextEditingController end;
  final QuietWindow quiet;
  final String timeZone;
  final bool enabled;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final startEmpty = start.text.trim().isEmpty;
    final endEmpty = end.text.trim().isEmpty;
    final startError = quiet.state == QuietState.invalid && startEmpty;
    final endError = quiet.state == QuietState.invalid && endEmpty;
    final malformed =
        quiet.state == QuietState.invalid && !startEmpty && !endEmpty;
    final note = switch (quiet.state) {
      QuietState.notSet => l10n.ruleEditorQuietNotSet,
      QuietState.equal => l10n.ruleEditorQuietEqual,
      QuietState.overnight => l10n.ruleEditorQuietOvernight,
      QuietState.daytime => l10n.ruleEditorQuietDaytime,
      QuietState.invalid => null,
    };

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.ruleEditorQuietHeading,
            style: tokens.typography.heading2.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space1),
        Text(
          '${l10n.ruleEditorQuietIntro} '
          '${l10n.ruleEditorQuietTimeZone(timeZone)}',
          style: tokens.typography.caption.copyWith(
            color: colors.textSecondary,
          ),
        ),
        SizedBox(height: space.space3),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: _ClockField(
                fieldKey: const ValueKey('rule-editor-quiet-start'),
                label: l10n.ruleEditorQuietStart,
                controller: start,
                enabled: enabled,
                errorText: startError || malformed
                    ? l10n.ruleEditorQuietInvalid
                    : null,
                onChanged: onChanged,
              ),
            ),
            SizedBox(width: space.space3),
            Expanded(
              child: _ClockField(
                fieldKey: const ValueKey('rule-editor-quiet-end'),
                label: l10n.ruleEditorQuietEnd,
                controller: end,
                enabled: enabled,
                errorText: endError || malformed
                    ? l10n.ruleEditorQuietInvalid
                    : null,
                onChanged: onChanged,
              ),
            ),
          ],
        ),
        if (note != null) ...[
          SizedBox(height: space.space2),
          Text(
            note,
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
        ],
      ],
    );
  }
}

class _ClockField extends StatelessWidget {
  const _ClockField({
    required this.fieldKey,
    required this.label,
    required this.controller,
    required this.enabled,
    required this.errorText,
    required this.onChanged,
  });

  final Key fieldKey;
  final String label;
  final TextEditingController controller;
  final bool enabled;
  final String? errorText;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return TextField(
      key: fieldKey,
      controller: controller,
      enabled: enabled,
      keyboardType: TextInputType.datetime,
      onChanged: (_) => onChanged(),
      decoration: InputDecoration(
        labelText: label,
        hintText: AppLocalizations.of(context).ruleEditorQuietHint,
        errorText: errorText,
        suffixIcon: IconButton(
          tooltip: label,
          icon: Icon(Icons.schedule, size: tokens.sizing.iconMd),
          onPressed: enabled ? () => _pick(context) : null,
        ),
      ),
    );
  }

  Future<void> _pick(BuildContext context) async {
    final current = _parse(controller.text) ?? TimeOfDay.now();
    final picked = await showTimePicker(
      context: context,
      initialTime: current,
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(alwaysUse24HourFormat: true),
        child: child!,
      ),
    );
    if (picked == null) {
      return;
    }
    controller.text =
        '${picked.hour.toString().padLeft(2, '0')}:'
        '${picked.minute.toString().padLeft(2, '0')}';
    onChanged();
  }

  TimeOfDay? _parse(String value) {
    final match = RegExp(r'^([01][0-9]|2[0-3]):([0-5][0-9])$')
        .firstMatch(value);
    if (match == null) {
      return null;
    }
    return TimeOfDay(
      hour: int.parse(match.group(1)!),
      minute: int.parse(match.group(2)!),
    );
  }
}

class _WarningNotice extends StatelessWidget {
  const _WarningNotice({required this.title, required this.body});

  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Semantics(
      liveRegion: true,
      child: Container(
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.amber100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.info_outline,
              size: tokens.sizing.iconMd,
              color: colors.amber900,
            ),
            SizedBox(width: space.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: tokens.typography.label.copyWith(
                      color: colors.amber900,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  SizedBox(height: space.space1),
                  Text(
                    body,
                    style: tokens.typography.caption.copyWith(
                      color: colors.amber900,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _DeleteRuleDialog extends StatefulWidget {
  const _DeleteRuleDialog({
    required this.scopeLabel,
    required this.categoryLabel,
    required this.onConfirm,
  });

  final String scopeLabel;
  final String categoryLabel;
  final Future<ApiFailure?> Function() onConfirm;

  @override
  State<_DeleteRuleDialog> createState() => _DeleteRuleDialogState();
}

class _DeleteRuleDialogState extends State<_DeleteRuleDialog> {
  bool _busy = false;
  ApiFailure? _failure;

  Future<void> _confirm() async {
    setState(() {
      _busy = true;
      _failure = null;
    });
    final failure = await widget.onConfirm();
    if (!mounted) {
      return;
    }
    if (failure == null) {
      Navigator.of(context).pop(true);
      return;
    }
    setState(() {
      _busy = false;
      _failure = failure;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;

    return AlertDialog(
      title: Text(l10n.ruleEditorDeleteTitle),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.ruleEditorDeleteBody(widget.categoryLabel, widget.scopeLabel),
          ),
          if (_failure != null) ...[
            SizedBox(height: space.space3),
            UmbraInlineError(
              message: l10n.ruleEditorDeleteError,
              retryLabel: l10n.retryLabel,
              onRetry: _busy ? () {} : _confirm,
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(false),
          child: Text(l10n.ruleEditorDeleteCancel),
        ),
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: tokens.colors.crimson700,
          ),
          onPressed: _busy ? null : _confirm,
          child: _busy
              ? SizedBox(
                  width: tokens.sizing.iconSm,
                  height: tokens.sizing.iconSm,
                  child: const CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.ruleEditorDeleteConfirm),
        ),
      ],
    );
  }
}

class _EditorSkeleton extends StatelessWidget {
  const _EditorSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final horizontal =
        umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width) ==
            UmbraDeviceClass.mobile
        ? space.space5
        : space.space6;

    return Semantics(
      label: l10n.ruleEditorLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space3),
          SizedBox(height: space.space2),
          UmbraSkeletonBox(height: space.space3, width: space.space8 * 4),
          SizedBox(height: space.space5),
          UmbraSkeletonBox(height: context.umbraSize.inputHeight),
          SizedBox(height: space.space4),
          UmbraSkeletonBox(height: context.umbraSize.inputHeight),
          SizedBox(height: space.space4),
          UmbraSkeletonBox(height: space.space8 * 2 + space.space3),
          SizedBox(height: space.space5),
          UmbraSkeletonBox(height: context.umbraSize.inputHeight),
          SizedBox(height: space.space5),
          FilledButton(onPressed: null, child: Text(l10n.ruleEditorSave)),
        ],
      ),
    );
  }
}

class _EditorFailure extends StatelessWidget {
  const _EditorFailure({
    required this.message,
    this.body,
    required this.onRetry,
    required this.onBack,
    required this.backLabel,
    required this.retryLabel,
  });

  final String message;
  final String? body;
  final VoidCallback? onRetry;
  final VoidCallback onBack;
  final String backLabel;
  final String retryLabel;

  @override
  Widget build(BuildContext context) {
    final space = context.umbraSpace;
    final horizontal =
        umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width) ==
            UmbraDeviceClass.mobile
        ? space.space5
        : space.space6;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.info_outline,
          headline: message,
          body: body,
          actionLabel: onRetry == null ? backLabel : retryLabel,
          onAction: onRetry ?? onBack,
        ),
        if (onRetry != null)
          Center(
            child: TextButton(onPressed: onBack, child: Text(backLabel)),
          ),
      ],
    );
  }
}
