import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/policy_controller.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';
import '../policy_routes.dart';
import 'widgets/default_policy_card.dart';
import 'widgets/policy_filter_bar.dart';
import 'widgets/policy_rule_row.dart';

/// Screen 12: what the shadow may do by default and the rules that narrow it.
///
/// The default decision card is the visual focus; the category filter, the
/// rule list, and the add action stay quieter (FEAT-005, EVT-027).
class PolicyScreen extends ConsumerStatefulWidget {
  const PolicyScreen({super.key});

  @override
  ConsumerState<PolicyScreen> createState() => _PolicyScreenState();
}

class _PolicyScreenState extends ConsumerState<PolicyScreen> {
  /// Null means every category. This is ephemeral screen state; the rules
  /// themselves live in [PolicyController].
  String? _filter;

  void _openRule(String ruleId) {
    context.push(PolicyRoutes.rule(ruleId));
  }

  void _addRule() {
    context.push(PolicyRoutes.newRule);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = ref.watch(policyLocaleProvider);
    final async = ref.watch(policyControllerProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(title: l10n.policyTitle, backTooltip: l10n.backLabel),
      body: async.when(
        loading: () => _PolicyBody(
          rules: const [],
          scopes: const PolicyScopes(),
          failed: false,
          offline: false,
          loading: true,
          filter: _filter,
          locale: locale,
          onFilter: (value) => setState(() => _filter = value),
          onAdd: _addRule,
          onOpen: _openRule,
          onRetry: () => ref.read(policyControllerProvider.notifier).retry(),
        ),
        error: (error, stack) => _PolicyFullError(
          onRetry: () => ref.read(policyControllerProvider.notifier).retry(),
        ),
        data: (data) => _PolicyBody(
          rules: data.rules,
          scopes: data.scopes,
          failed: data.failed,
          offline: data.offline,
          loading: false,
          filter: _filter,
          locale: locale,
          onFilter: (value) => setState(() => _filter = value),
          onAdd: _addRule,
          onOpen: _openRule,
          onRetry: () => ref.read(policyControllerProvider.notifier).retry(),
        ),
      ),
    );
  }
}

class _PolicyBody extends StatelessWidget {
  const _PolicyBody({
    required this.rules,
    required this.scopes,
    required this.failed,
    required this.offline,
    required this.loading,
    required this.filter,
    required this.locale,
    required this.onFilter,
    required this.onAdd,
    required this.onOpen,
    required this.onRetry,
  });

  final List<PolicyRule> rules;
  final PolicyScopes scopes;
  final bool failed;
  final bool offline;
  final bool loading;
  final String? filter;
  final String locale;
  final ValueChanged<String?> onFilter;
  final VoidCallback onAdd;
  final ValueChanged<String> onOpen;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final wide =
        context.umbra.deviceClass == UmbraDeviceClass.tablet ||
        context.umbra.deviceClass == UmbraDeviceClass.desktop;

    final visibleRules = filter == null
        ? rules
        : rules.where((rule) => rule.actionCategory == filter).toList();

    final defaults = DefaultPolicyCard(rules: rules);
    final rulesPane = _RulesPane(
      rules: rules,
      visibleRules: visibleRules,
      scopes: scopes,
      failed: failed,
      offline: offline,
      loading: loading,
      filter: filter,
      locale: locale,
      onFilter: onFilter,
      onAdd: onAdd,
      onOpen: onOpen,
      onRetry: onRetry,
    );

    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: wide ? spacing.space6 : spacing.space4,
        vertical: spacing.space4,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (offline) ...[
                UmbraInlineNotice(
                  message: l10n.policyOfflineBody,
                  tone: UmbraNoticeTone.warning,
                  icon: Icons.cloud_off_outlined,
                ),
                SizedBox(height: spacing.space5),
              ],
              if (wide)
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 5, child: defaults),
                    SizedBox(width: spacing.space6),
                    Expanded(flex: 4, child: rulesPane),
                  ],
                )
              else ...[
                defaults,
                SizedBox(height: spacing.space6),
                rulesPane,
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _RulesPane extends StatelessWidget {
  const _RulesPane({
    required this.rules,
    required this.visibleRules,
    required this.scopes,
    required this.failed,
    required this.offline,
    required this.loading,
    required this.filter,
    required this.locale,
    required this.onFilter,
    required this.onAdd,
    required this.onOpen,
    required this.onRetry,
  });

  final List<PolicyRule> rules;
  final List<PolicyRule> visibleRules;
  final PolicyScopes scopes;
  final bool failed;
  final bool offline;
  final bool loading;
  final String? filter;
  final String locale;
  final ValueChanged<String?> onFilter;
  final VoidCallback onAdd;
  final ValueChanged<String> onOpen;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Expanded(
              child: Text(
                l10n.policyRulesHeading,
                style: type.heading2.copyWith(color: colors.textPrimary),
              ),
            ),
            SizedBox(width: spacing.space3),
            UmbraButton(
              label: l10n.policyAddRule,
              icon: Icons.add,
              variant: UmbraButtonVariant.secondary,
              onPressed: offline || loading ? null : onAdd,
            ),
          ],
        ),
        if (!loading && rules.isNotEmpty) ...[
          SizedBox(height: spacing.space4),
          PolicyFilterBar(selected: filter, onSelected: onFilter),
        ],
        SizedBox(height: spacing.space4),
        if (loading)
          UmbraLoadingState(label: l10n.policyLoading, rows: 3)
        else ...[
          if (failed) ...[
            UmbraErrorState(
              headline: l10n.policyLoadError,
              body: l10n.policyIntro,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
            if (visibleRules.isNotEmpty) SizedBox(height: spacing.space5),
          ],
          if (rules.isEmpty && !failed)
            UmbraEmptyState(
              compact: true,
              icon: Icons.policy_outlined,
              headline: l10n.policyEmptyTitle,
              body: l10n.policyEmptyBody,
              actionLabel: l10n.policyEmptyAction,
              onAction: offline ? null : onAdd,
            )
          else if (visibleRules.isEmpty && !failed)
            UmbraEmptyState(
              compact: true,
              icon: Icons.filter_alt_off_outlined,
              headline: l10n.policyFilteredEmptyTitle,
              body: l10n.policyFilteredEmptyBody,
              actionLabel: l10n.policyFilteredEmptyAction,
              onAction: () => onFilter(null),
            )
          else
            for (final rule in visibleRules)
              PolicyRuleRow(
                rule: rule,
                scopes: scopes,
                locale: locale,
                onTap: offline ? null : () => onOpen(rule.id),
              ),
        ],
      ],
    );
  }
}

class _PolicyFullError extends StatelessWidget {
  const _PolicyFullError({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    return Padding(
      padding: EdgeInsets.all(spacing.space4),
      child: UmbraErrorState(
        headline: l10n.policyLoadError,
        body: l10n.policyIntro,
        retryLabel: l10n.retryLabel,
        onRetry: onRetry,
      ),
    );
  }
}
