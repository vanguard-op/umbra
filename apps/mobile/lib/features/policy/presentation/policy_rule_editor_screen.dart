import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../friends/presentation/widgets/group_name_sheet.dart';
import '../controllers/rule_editor_controller.dart';
import '../data/policy_format.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';
import '../policy_routes.dart';
import 'policy_labels.dart';

/// Screen 13: set one rule's scope, action, decision, spend limit, and quiet
/// hours (FEAT-005, C-001).
///
/// The live rule summary and the decision control own the first view; the
/// scope, action, and limit fields support them. The screen owns the typed
/// values; [RuleEditorController] owns the read and the writes.
class PolicyRuleEditorScreen extends ConsumerStatefulWidget {
  const PolicyRuleEditorScreen({super.key, required this.ruleId});

  final String ruleId;

  @override
  ConsumerState<PolicyRuleEditorScreen> createState() =>
      _PolicyRuleEditorScreenState();
}

class _PolicyRuleEditorScreenState
    extends ConsumerState<PolicyRuleEditorScreen> {
  final _spendController = TextEditingController();
  final _quietStartController = TextEditingController();
  final _quietEndController = TextEditingController();

  String _scopeType = 'global';
  String? _scopeId;
  String? _category;
  String _decision = 'allow';

  bool _seeded = false;
  bool _saving = false;
  bool _deleting = false;
  bool _saveFailed = false;
  bool _saveConflict = false;
  bool _deleteFailed = false;
  bool _groupCreated = false;

  @override
  void dispose() {
    _spendController.dispose();
    _quietStartController.dispose();
    _quietEndController.dispose();
    super.dispose();
  }

  void _seedIfNeeded(RuleEditorData data) {
    if (_seeded) {
      return;
    }
    _seeded = true;
    final rule = data.rule;
    if (rule == null) {
      return;
    }
    _scopeType = rule.scopeType;
    _scopeId = rule.scopeId;
    _category = rule.actionCategory;
    _decision = rule.decision;
    _spendController.text = rule.spendLimitCents?.toString() ?? '';
    _quietStartController.text = rule.quietStart ?? '';
    _quietEndController.text = rule.quietEnd ?? '';
  }

  void _leaveEditor() {
    if (context.canPop()) {
      context.pop();
    } else {
      context.go(PolicyRoutes.policy);
    }
  }

  Future<void> _pickScope(RuleEditorData data) async {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final options = _scopeOptions(data, l10n);
    final hasGroups = data.scopes.groups.isNotEmpty;

    final selected = await UmbraSheet.show<_ScopeOption>(
      context,
      title: l10n.ruleEditorScopeLabel,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.sizeOf(context).height * 0.55,
        ),
        child: ListView(
          shrinkWrap: true,
          children: [
            if (!hasGroups)
              Padding(
                padding: EdgeInsets.only(bottom: spacing.space3),
                child: Text(
                  l10n.ruleEditorScopeNoGroups,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
              ),
            for (final option in options) ...[
              Builder(
                builder: (context) {
                  final isSelected =
                      option.type == _scopeType && option.id == _scopeId;
                  return UmbraListRow(
                    title: option.label,
                    trailing: isSelected
                        ? Icon(
                            Icons.check,
                            size: context.umbraSize.iconMd,
                            color: colors.dusk700,
                          )
                        : null,
                    onTap: () => Navigator.of(context).pop(option),
                  );
                },
              ),
              Divider(height: spacing.space1, color: colors.border),
            ],
            UmbraListRow(
              leading: Icon(
                Icons.group_add_outlined,
                size: context.umbraSize.iconMd,
                color: colors.textSecondary,
              ),
              title: l10n.ruleEditorScopeNewGroup,
              onTap: () =>
                  Navigator.of(context).pop(const _ScopeOption.newGroup()),
            ),
          ],
        ),
      ),
    );

    if (selected == null || !mounted) {
      return;
    }
    if (selected.isNewGroup) {
      await _createGroup(data);
      return;
    }
    setState(() {
      _scopeType = selected.type;
      _scopeId = selected.id;
      _groupCreated = false;
    });
    ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .noteScope(scopeType: selected.type, scopeId: selected.id);
  }

  /// Creates a group from the Screen 13 New group action and returns with it
  /// chosen in the scope (FEAT-005, Flow 10 alternate path E).
  Future<void> _createGroup(RuleEditorData data) async {
    final created = await GroupNameSheet.show<PolicyGroup>(
      context,
      existingNames: data.scopes.groups.values.toList(),
      onCreate: (name) => ref.read(policyApiProvider).createGroup(name),
    );
    if (created == null || !mounted) {
      return;
    }
    ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .rememberGroup(created.id, created.name);
    setState(() {
      _scopeType = 'group';
      _scopeId = created.id;
      _groupCreated = true;
    });
  }

  List<_ScopeOption> _scopeOptions(RuleEditorData data, AppLocalizations l10n) {
    final options = <_ScopeOption>[
      _ScopeOption(type: 'global', id: null, label: l10n.ruleEditorScopeGlobal),
    ];

    if (data.rule?.scopeType == 'category') {
      options.add(
        _ScopeOption(
          type: 'category',
          id: null,
          label: l10n.ruleEditorScopeCategory,
        ),
      );
    }

    data.scopes.friendships.forEach((id, name) {
      options.add(
        _ScopeOption(
          type: 'relationship',
          id: id,
          label: l10n.ruleEditorScopeFriend(name),
        ),
      );
    });

    data.scopes.groups.forEach((id, name) {
      options.add(
        _ScopeOption(
          type: 'group',
          id: id,
          label: l10n.ruleEditorScopeGroup(name),
        ),
      );
    });

    final currentMissing =
        (_scopeType == 'relationship' &&
            !data.scopes.friendships.containsKey(_scopeId)) ||
        (_scopeType == 'group' && !data.scopes.groups.containsKey(_scopeId));
    if (currentMissing) {
      options.add(
        _ScopeOption(
          type: _scopeType,
          id: _scopeId,
          label: l10n.ruleEditorScopeRemoved,
        ),
      );
    }

    return options;
  }

  String _scopeFieldLabel(RuleEditorData data, AppLocalizations l10n) {
    for (final option in _scopeOptions(data, l10n)) {
      if (option.type == _scopeType && option.id == _scopeId) {
        return option.label;
      }
    }
    return l10n.ruleEditorScopeRemoved;
  }

  String _scopeSummary(
    RuleEditorData data,
    AppLocalizations l10n,
    String? categoryLabel,
  ) {
    return switch (_scopeType) {
      'global' => l10n.ruleEditorSummaryScopeGlobal,
      'category' =>
        categoryLabel == null
            ? l10n.ruleEditorSummaryChoose
            : l10n.ruleEditorSummaryScopeCategory(categoryLabel),
      'relationship' =>
        _scopeId != null && data.scopes.friendships[_scopeId] != null
            ? l10n.ruleEditorSummaryScopeFriend(
                data.scopes.friendships[_scopeId]!,
              )
            : l10n.ruleEditorScopeRemoved,
      'group' =>
        _scopeId != null && data.scopes.groups[_scopeId] != null
            ? l10n.ruleEditorSummaryScopeGroup(data.scopes.groups[_scopeId]!)
            : l10n.ruleEditorScopeRemoved,
      _ => l10n.ruleEditorScopeRemoved,
    };
  }

  bool _spendIsValid(String value) {
    if (value.isEmpty) {
      return true;
    }
    return RegExp(r'^\d+$').hasMatch(value);
  }

  bool _canSave(QuietWindow quiet, String spend) {
    if (_saving || _deleting || _category == null) {
      return false;
    }
    if (!quiet.isValid || !_spendIsValid(spend)) {
      return false;
    }
    if ((_scopeType == 'relationship' || _scopeType == 'group') &&
        _scopeId == null) {
      return false;
    }
    return true;
  }

  Future<void> _save(
    RuleEditorData data,
    QuietWindow quiet,
    String spend,
  ) async {
    if (!_canSave(quiet, spend)) {
      return;
    }

    final hasWindow =
        quiet.state == QuietState.overnight ||
        quiet.state == QuietState.daytime;
    final hadSpend = data.rule?.spendLimitCents != null;
    final hadWindow =
        data.rule?.quietStart != null && data.rule?.quietEnd != null;

    final draft = PolicyRuleDraft(
      ruleId: data.rule?.id,
      scopeType: _scopeType,
      scopeId: _scopeType == 'relationship' || _scopeType == 'group'
          ? _scopeId
          : null,
      actionCategory: _category!,
      decision: _decision,
      spendLimitCents: spend.isEmpty ? null : int.parse(spend),
      quietStart: hasWindow ? _quietStartController.text.trim() : null,
      quietEnd: hasWindow ? _quietEndController.text.trim() : null,
      clearSpendLimit: hadSpend && spend.isEmpty,
      clearQuietWindow: hadWindow && !hasWindow,
    );

    setState(() {
      _saving = true;
      _saveFailed = false;
      _saveConflict = false;
    });

    final result = await ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .save(draft);

    if (!mounted) {
      return;
    }

    switch (result.status) {
      case RuleWriteStatus.success:
        _leaveEditor();
        return;
      case RuleWriteStatus.conflict:
        setState(() {
          _saving = false;
          _saveConflict = true;
        });
        return;
      case RuleWriteStatus.failure:
        setState(() {
          _saving = false;
          _saveFailed = true;
        });
        return;
    }
  }

  Future<void> _confirmDelete(RuleEditorData data) async {
    final rule = data.rule;
    if (rule == null) {
      return;
    }
    final l10n = AppLocalizations.of(context);
    final categoryLabel = policyCategoryLabel(l10n, rule.actionCategory);
    final scopeLabel = policyScopeLabel(l10n, rule, data.scopes);

    final confirmed = await UmbraDialog.show(
      context,
      title: l10n.ruleEditorDeleteTitle,
      content: Text(l10n.ruleEditorDeleteBody(categoryLabel, scopeLabel)),
      cancelLabel: l10n.ruleEditorDeleteCancel,
      confirmLabel: l10n.ruleEditorDeleteConfirm,
      destructive: true,
    );
    if (confirmed != true || !mounted) {
      return;
    }

    setState(() {
      _deleting = true;
      _deleteFailed = false;
    });

    final result = await ref
        .read(ruleEditorControllerProvider(widget.ruleId).notifier)
        .delete(rule);

    if (!mounted) {
      return;
    }
    if (result.status == RuleWriteStatus.success) {
      _leaveEditor();
      return;
    }
    setState(() {
      _deleting = false;
      _deleteFailed = true;
    });
  }

  void _retryLoad() {
    setState(() => _seeded = false);
    ref.invalidate(ruleEditorControllerProvider(widget.ruleId));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final provider = ruleEditorControllerProvider(widget.ruleId);
    final async = ref.watch(provider);

    ref.listen(provider, (previous, next) {
      final data = next.asData?.value;
      if (data != null && !_seeded) {
        setState(() => _seedIfNeeded(data));
      }
    });

    final title = widget.ruleId == RuleEditorController.newRuleId
        ? l10n.ruleEditorNewTitle
        : l10n.ruleEditorEditTitle;

    return UmbraScaffold(
      appBar: UmbraAppBar(title: title, backTooltip: l10n.ruleEditorBackPolicy),
      body: async.when(
        loading: () => const _EditorSkeleton(),
        error: (error, stack) => _EditorFrame(
          child: UmbraErrorState(
            headline: l10n.ruleEditorLoadError,
            body: l10n.ruleEditorIntro,
            retryLabel: l10n.retryLabel,
            onRetry: _retryLoad,
          ),
        ),
        data: (data) {
          if (data.failed) {
            return _EditorFrame(
              child: UmbraErrorState(
                headline: l10n.ruleEditorLoadError,
                body: l10n.ruleEditorIntro,
                retryLabel: l10n.retryLabel,
                onRetry: _retryLoad,
              ),
            );
          }
          if (data.missing) {
            return _EditorFrame(
              child: UmbraEmptyState(
                icon: Icons.search_off_outlined,
                headline: l10n.ruleEditorMissingTitle,
                body: l10n.ruleEditorMissingBody,
                actionLabel: l10n.ruleEditorBackPolicy,
                onAction: _leaveEditor,
              ),
            );
          }
          _seedIfNeeded(data);
          return _buildForm(context, data);
        },
      ),
    );
  }

  Widget _buildForm(BuildContext context, RuleEditorData data) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final locale = ref.watch(policyLocaleProvider);

    final spend = _spendController.text.trim();
    final quiet = classifyQuietWindow(
      _quietStartController.text.trim(),
      _quietEndController.text.trim(),
    );
    final categoryLabel = _category == null
        ? null
        : policyCategoryLabel(l10n, _category!);
    final scopeSummary = _scopeSummary(data, l10n, categoryLabel);
    final decisionLabel = _editorDecisionLabel(l10n, _decision);
    final spendError = _spendIsValid(spend) ? null : l10n.ruleEditorSpendError;
    final canSave = _canSave(quiet, spend);
    final conflict = _category == null
        ? null
        : moreSpecificRule(
            data.rules,
            currentId: data.rule?.id ?? '',
            scopeType: _scopeType,
            actionCategory: _category!,
          );

    final String startError;
    final String endError;
    if (quiet.state == QuietState.invalid) {
      final startText = _quietStartController.text.trim();
      final endText = _quietEndController.text.trim();
      startError = startText.isEmpty || !isValidClock(startText)
          ? l10n.ruleEditorQuietInvalid
          : '';
      endError = endText.isEmpty || !isValidClock(endText)
          ? l10n.ruleEditorQuietInvalid
          : '';
    } else {
      startError = '';
      endError = '';
    }

    return _EditorFrame(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.ruleEditorIntro,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space5),
          _RuleSummary(
            label: l10n.ruleEditorSummaryLabel,
            headline: _category == null
                ? l10n.ruleEditorSummaryChoose
                : l10n.ruleEditorSummaryDecision(decisionLabel, categoryLabel!),
            scope: scopeSummary,
            spendLine: spend.isNotEmpty && _spendIsValid(spend)
                ? l10n.ruleEditorSummarySpend(
                    formatSpend(int.parse(spend), locale),
                  )
                : null,
            quietLine: quiet.state == QuietState.invalid
                ? l10n.ruleEditorSummaryQuietInvalid
                : quiet.window == null
                ? l10n.ruleEditorSummaryNoQuiet
                : l10n.ruleEditorSummaryQuiet(quiet.window!),
            emptyGroupLine: _scopeType == 'group' && data.selectedGroupEmpty
                ? l10n.ruleEditorSummaryEmptyGroup
                : null,
          ),
          SizedBox(height: spacing.space6),
          Text(
            l10n.ruleEditorDecisionLegend,
            style: type.label.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space3),
          for (final option in _decisionOptions(l10n)) ...[
            _DecisionOption(
              label: option.label,
              body: option.body,
              icon: policyDecisionIcon(option.value),
              selected: _decision == option.value,
              onTap: () => setState(() => _decision = option.value),
            ),
            SizedBox(height: spacing.space2),
          ],
          SizedBox(height: spacing.space4),
          _PickerField(
            label: l10n.ruleEditorScopeLabel,
            value: _scopeFieldLabel(data, l10n),
            onTap: () => _pickScope(data),
          ),
          if (_groupCreated) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: l10n.ruleEditorGroupCreated,
              tone: UmbraNoticeTone.success,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space5),
          Text(
            l10n.ruleEditorCategoryLabel,
            style: type.label.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space3),
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            children: [
              for (final category in policyCategories)
                _SelectablePill(
                  label: policyCategoryLabel(l10n, category),
                  selected: _category == category,
                  onTap: () => setState(() => _category = category),
                ),
            ],
          ),
          if (_category == null) ...[
            SizedBox(height: spacing.space1),
            Text(
              l10n.ruleEditorCategoryPlaceholder,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ],
          SizedBox(height: spacing.space5),
          UmbraField(
            label: l10n.ruleEditorSpendLabel,
            hint: l10n.ruleEditorSpendHint,
            helper: data.rule?.spendLimitCents != null && spend.isEmpty
                ? l10n.ruleEditorSpendRemoveHint
                : l10n.ruleEditorSpendHint,
            errorText: spendError,
            controller: _spendController,
            keyboardType: TextInputType.number,
            onChanged: (_) => setState(() {}),
          ),
          SizedBox(height: spacing.space6),
          Text(
            l10n.ruleEditorQuietHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.ruleEditorQuietIntro,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.ruleEditorQuietTimeZone(data.timeZone),
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space4),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: UmbraField(
                  label: l10n.ruleEditorQuietStart,
                  hint: l10n.ruleEditorQuietHint,
                  errorText: startError.isEmpty ? null : startError,
                  controller: _quietStartController,
                  keyboardType: TextInputType.datetime,
                  onChanged: (_) => setState(() {}),
                ),
              ),
              SizedBox(width: spacing.space3),
              Expanded(
                child: UmbraField(
                  label: l10n.ruleEditorQuietEnd,
                  hint: l10n.ruleEditorQuietHint,
                  errorText: endError.isEmpty ? null : endError,
                  controller: _quietEndController,
                  keyboardType: TextInputType.datetime,
                  onChanged: (_) => setState(() {}),
                ),
              ),
            ],
          ),
          if (quiet.state != QuietState.invalid) ...[
            SizedBox(height: spacing.space2),
            Text(
              _quietNote(l10n, quiet),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ],
          if (conflict != null) ...[
            SizedBox(height: spacing.space5),
            _TitledNotice(
              title: l10n.ruleEditorConflictTitle,
              body: l10n.ruleEditorConflictBody(
                policyScopeLabel(l10n, conflict, data.scopes),
                policyCategoryLabel(l10n, conflict.actionCategory),
              ),
              tone: UmbraNoticeTone.warning,
              icon: Icons.layers_outlined,
            ),
          ],
          if (_saveConflict) ...[
            SizedBox(height: spacing.space4),
            _TitledNotice(
              title: l10n.ruleEditorConflictOnSaveTitle,
              body: l10n.ruleEditorConflictOnSaveBody,
              tone: UmbraNoticeTone.warning,
              icon: Icons.layers_outlined,
            ),
          ],
          if (_saveFailed) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.ruleEditorSaveError,
              tone: UmbraNoticeTone.danger,
              actionLabel: l10n.retryLabel,
              onAction: () => _save(data, quiet, spend),
              liveRegion: true,
            ),
          ],
          if (_deleteFailed) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.ruleEditorDeleteError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space6),
          UmbraButton(
            label: l10n.ruleEditorSave,
            expand: true,
            loading: _saving,
            onPressed: canSave ? () => _save(data, quiet, spend) : null,
          ),
          if (data.rule != null) ...[
            SizedBox(height: spacing.space3),
            UmbraButton(
              label: l10n.ruleEditorDelete,
              icon: Icons.delete_outline,
              variant: UmbraButtonVariant.ghost,
              loading: _deleting,
              onPressed: _saving ? null : () => _confirmDelete(data),
            ),
          ],
          SizedBox(height: spacing.space8),
        ],
      ),
    );
  }

  String _quietNote(AppLocalizations l10n, QuietWindow quiet) {
    return switch (quiet.state) {
      QuietState.notSet => l10n.ruleEditorQuietNotSet,
      QuietState.equal => l10n.ruleEditorQuietEqual,
      QuietState.overnight => l10n.ruleEditorQuietOvernight,
      QuietState.daytime => l10n.ruleEditorQuietDaytime,
      QuietState.invalid => l10n.ruleEditorQuietInvalid,
    };
  }

  List<_DecisionChoice> _decisionOptions(AppLocalizations l10n) {
    return [
      _DecisionChoice(
        value: 'allow',
        label: l10n.ruleEditorDecisionAllow,
        body: l10n.ruleEditorDecisionAllowBody,
      ),
      _DecisionChoice(
        value: 'ask',
        label: l10n.ruleEditorDecisionAsk,
        body: l10n.ruleEditorDecisionAskBody,
      ),
      _DecisionChoice(
        value: 'block',
        label: l10n.ruleEditorDecisionBlock,
        body: l10n.ruleEditorDecisionBlockBody,
      ),
    ];
  }

  /// The summary uses the editor's own decision wording so it matches the
  /// control the owner just chose (Screen 13 live rule summary).
  String _editorDecisionLabel(AppLocalizations l10n, String decision) {
    return switch (decision) {
      'allow' => l10n.ruleEditorDecisionAllow,
      'ask' => l10n.ruleEditorDecisionAsk,
      'block' => l10n.ruleEditorDecisionBlock,
      _ => decision,
    };
  }
}

class _EditorFrame extends StatelessWidget {
  const _EditorFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.all(spacing.space4),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
          child: child,
        ),
      ),
    );
  }
}

class _EditorSkeleton extends StatelessWidget {
  const _EditorSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    return Semantics(
      container: true,
      label: l10n.ruleEditorLoading,
      child: ExcludeSemantics(
        child: SingleChildScrollView(
          padding: EdgeInsets.all(spacing.space4),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  UmbraSkeleton(
                    height: spacing.space7,
                    borderRadius: UmbraRadii.lg,
                  ),
                  SizedBox(height: spacing.space5),
                  UmbraSkeleton(
                    height: spacing.space8,
                    borderRadius: UmbraRadii.lg,
                  ),
                  SizedBox(height: spacing.space5),
                  for (var index = 0; index < 3; index++) ...[
                    UmbraSkeleton(
                      height: sizing.inputHeight,
                      borderRadius: UmbraRadii.md,
                    ),
                    SizedBox(height: spacing.space3),
                  ],
                  SizedBox(height: spacing.space4),
                  Row(
                    children: [
                      Expanded(
                        child: UmbraSkeleton(
                          height: sizing.inputHeight,
                          borderRadius: UmbraRadii.md,
                        ),
                      ),
                      SizedBox(width: spacing.space3),
                      Expanded(
                        child: UmbraSkeleton(
                          height: sizing.inputHeight,
                          borderRadius: UmbraRadii.md,
                        ),
                      ),
                    ],
                  ),
                  SizedBox(height: spacing.space6),
                  UmbraButton(
                    label: l10n.ruleEditorSave,
                    expand: true,
                    onPressed: null,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RuleSummary extends StatelessWidget {
  const _RuleSummary({
    required this.label,
    required this.headline,
    required this.scope,
    this.spendLine,
    this.quietLine,
    this.emptyGroupLine,
  });

  final String label;
  final String headline;
  final String scope;
  final String? spendLine;
  final String? quietLine;
  final String? emptyGroupLine;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space2),
          AnimatedSwitcher(
            duration: UmbraMotion.resolve(context, UmbraMotion.fast),
            switchInCurve: UmbraMotion.curveFor(context),
            child: Text(
              headline,
              key: ValueKey(headline),
              style: type.heading1.copyWith(color: colors.textPrimary),
            ),
          ),
          SizedBox(height: spacing.space2),
          Text(scope, style: type.body.copyWith(color: colors.textSecondary)),
          if (spendLine != null) ...[
            SizedBox(height: spacing.space1),
            Text(
              spendLine!,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ],
          if (quietLine != null) ...[
            SizedBox(height: spacing.space1),
            Text(
              quietLine!,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ],
          if (emptyGroupLine != null) ...[
            SizedBox(height: spacing.space1),
            Text(
              emptyGroupLine!,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ],
        ],
      ),
    );
  }
}

class _DecisionOption extends StatelessWidget {
  const _DecisionOption({
    required this.label,
    required this.body,
    required this.icon,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final String body;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.md);

    return Semantics(
      button: true,
      selected: selected,
      label: '$label. $body',
      child: ExcludeSemantics(
        child: Material(
          color: selected ? colors.dusk100 : colors.surface,
          borderRadius: radius,
          child: InkWell(
            onTap: onTap,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  borderRadius: radius,
                  border: Border.all(
                    color: selected ? colors.dusk300 : colors.border,
                  ),
                ),
                child: Padding(
                  padding: EdgeInsets.all(spacing.space4),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        icon,
                        size: sizing.iconLg,
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                      SizedBox(width: spacing.space3),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              label,
                              style: type.bodyLg.copyWith(
                                color: colors.textPrimary,
                              ),
                            ),
                            SizedBox(height: spacing.space1),
                            Text(
                              body,
                              style: type.caption.copyWith(
                                color: colors.textSecondary,
                              ),
                            ),
                          ],
                        ),
                      ),
                      Icon(
                        selected
                            ? Icons.radio_button_checked
                            : Icons.radio_button_unchecked,
                        size: sizing.iconMd,
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _SelectablePill extends StatelessWidget {
  const _SelectablePill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.full);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: selected ? colors.dusk100 : colors.surface,
                  borderRadius: radius,
                  border: Border.all(
                    color: selected ? colors.dusk300 : colors.border,
                  ),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space4,
                    vertical: spacing.space2,
                  ),
                  child: Center(
                    widthFactor: 1,
                    child: Text(
                      label,
                      style: type.label.copyWith(
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _PickerField extends StatelessWidget {
  const _PickerField({
    required this.label,
    required this.value,
    required this.onTap,
  });

  final String label;
  final String value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      button: true,
      label: '$label, $value',
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            focusColor: colors.dusk100,
            child: InputDecorator(
              decoration: InputDecoration(
                labelText: label,
                suffixIcon: Icon(
                  Icons.expand_more,
                  size: sizing.iconMd,
                  color: colors.textSecondary,
                ),
              ),
              child: Text(
                value,
                style: type.body.copyWith(color: colors.textPrimary),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _TitledNotice extends StatelessWidget {
  const _TitledNotice({
    required this.title,
    required this.body,
    required this.tone,
    required this.icon,
  });

  final String title;
  final String body;
  final UmbraNoticeTone tone;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final (background, border, foreground) = switch (tone) {
      UmbraNoticeTone.neutral => (colors.ink200, colors.ink300, colors.ink900),
      UmbraNoticeTone.info => (colors.dusk100, colors.dusk300, colors.dusk700),
      UmbraNoticeTone.success => (
        colors.sage100,
        colors.sage300,
        colors.sage700,
      ),
      UmbraNoticeTone.warning => (
        colors.clay100,
        colors.clay300,
        colors.clay700,
      ),
      UmbraNoticeTone.danger => (
        colors.crimson100,
        colors.crimson300,
        colors.crimson700,
      ),
    };

    return Semantics(
      container: true,
      liveRegion: true,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: background,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: border),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, size: sizing.iconMd, color: foreground),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: type.body.copyWith(color: foreground)),
                    SizedBox(height: spacing.space1),
                    Text(body, style: type.body.copyWith(color: foreground)),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ScopeOption {
  const _ScopeOption({
    required this.type,
    required this.id,
    required this.label,
  });

  /// The sheet's New group action, which opens the group name sheet instead
  /// of selecting a scope (Screen 13 New group).
  const _ScopeOption.newGroup() : type = _newGroupType, id = null, label = '';

  static const _newGroupType = '__new_group__';

  final String type;
  final String? id;
  final String label;

  bool get isNewGroup => type == _newGroupType;
}

class _DecisionChoice {
  const _DecisionChoice({
    required this.value,
    required this.label,
    required this.body,
  });

  final String value;
  final String label;
  final String body;
}
