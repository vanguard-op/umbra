import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/policy_controller.dart';
import '../data/policy_format.dart';
import '../data/policy_models.dart';
import '../data/policy_providers.dart';
import '../policy_routes.dart';
import 'policy_labels.dart';

/// Screen 12: Policy (FEAT-005).
///
/// The default decision per action category owns the first view, because it
/// tells the owner what happens without any rule. The owner's rows sit beneath
/// it, filtered by the category tabs; each row opens Screen 13.
class PolicyScreen extends ConsumerStatefulWidget {
  const PolicyScreen({super.key});

  @override
  ConsumerState<PolicyScreen> createState() => _PolicyScreenState();
}

class _PolicyScreenState extends ConsumerState<PolicyScreen> {
  String? _category;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(policyControllerProvider);
    final locale = ref.watch(policyLocaleProvider);
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final horizontal = device == UmbraDeviceClass.mobile
        ? context.umbraSpace.space5
        : context.umbraSpace.space6;
    final maxWidth = switch (device) {
      UmbraDeviceClass.mobile => double.infinity,
      UmbraDeviceClass.tablet => context.umbraSpace.space8 * 12,
      UmbraDeviceClass.desktop => context.umbraSpace.space8 * 14,
    };

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => _back(context),
        ),
        title: Text(l10n.policyTitle),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: maxWidth),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _PolicySkeleton(horizontal: horizontal),
              error: (error, stack) => _PolicyFailure(
                horizontal: horizontal,
                onRetry: () =>
                    ref.read(policyControllerProvider.notifier).retry(),
              ),
              data: (value) => _PolicyContent(
                data: value,
                category: _category,
                locale: locale,
                horizontal: horizontal,
                onCategory: (category) => setState(() => _category = category),
                onAdd: value.offline
                    ? null
                    : () => context.push(PolicyRoutes.newRule),
                onOpen: (rule) => context.push(PolicyRoutes.rule(rule.id)),
                onRetry: () =>
                    ref.read(policyControllerProvider.notifier).retry(),
              ),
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
    context.go('/settings');
  }
}

class _PolicyContent extends StatelessWidget {
  const _PolicyContent({
    required this.data,
    required this.category,
    required this.locale,
    required this.horizontal,
    required this.onCategory,
    required this.onAdd,
    required this.onOpen,
    required this.onRetry,
  });

  final PolicyData data;
  final String? category;
  final String locale;
  final double horizontal;
  final ValueChanged<String?> onCategory;
  final VoidCallback? onAdd;
  final ValueChanged<PolicyRule> onOpen;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    final filtered = category == null
        ? data.rules
        : data.rules
              .where((rule) => rule.actionCategory == category)
              .toList(growable: false);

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
          _Intro(onAdd: onAdd),
          if (data.offline) ...[
            SizedBox(height: space.space4),
            UmbraOfflineNotice(
              message: '${l10n.policyOfflineTitle}. ${l10n.policyOfflineBody}',
            ),
          ],
          if (data.failed && !data.offline) ...[
            SizedBox(height: space.space4),
            UmbraInlineError(
              message: l10n.policyLoadError,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            ),
          ],
          SizedBox(height: space.space5),
          _DefaultPolicyCard(rules: data.rules),
          SizedBox(height: space.space5),
          if (data.failed && !data.offline && data.rules.isEmpty)
            const SizedBox.shrink()
          else ...[
            _CategoryFilter(selected: category, onSelected: onCategory),
            SizedBox(height: space.space4),
            if (data.rules.isEmpty)
              UmbraEmptyState(
                headline: l10n.policyEmptyTitle,
                body: l10n.policyEmptyBody,
                actionLabel: l10n.policyEmptyAction,
                onAction: onAdd,
              )
            else if (filtered.isEmpty)
              UmbraEmptyState(
                headline: l10n.policyFilteredEmptyTitle,
                body: l10n.policyFilteredEmptyBody,
                actionLabel: l10n.policyFilteredEmptyAction,
                onAction: () => onCategory(null),
              )
            else ...[
              Semantics(
                header: true,
                child: Text(
                  l10n.policyRulesHeading,
                  style: context.umbraType.heading2.copyWith(
                    color: context.umbraColors.textPrimary,
                  ),
                ),
              ),
              SizedBox(height: space.space3),
              for (final rule in filtered) ...[
                _RuleRow(
                  key: ValueKey('policy-rule-${rule.id}'),
                  rule: rule,
                  scopes: data.scopes,
                  locale: locale,
                  onTap: data.offline ? null : () => onOpen(rule),
                ),
                SizedBox(height: space.space2),
              ],
            ],
          ],
        ],
      ),
    );
  }
}

class _Intro extends StatelessWidget {
  const _Intro({required this.onAdd});

  final VoidCallback? onAdd;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    // The app bar already names the screen; the intro names the task and the
    // add action stays secondary beside it.
    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: space.space4,
      runSpacing: space.space3,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: space.space8 * 8),
          child: Text(
            l10n.policyIntro,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
        ),
        OutlinedButton(onPressed: onAdd, child: Text(l10n.policyAddRule)),
      ],
    );
  }
}

class _DefaultPolicyCard extends StatelessWidget {
  const _DefaultPolicyCard({required this.rules});

  final List<PolicyRule> rules;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.policyDefaultsHeading,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space2),
          Text(
            l10n.policyDefaultsBody,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space4),
          if (device == UmbraDeviceClass.mobile)
            Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                for (final category in policyCategories)
                  _DefaultDecisionRow(
                    category: category,
                    decision: defaultDecisionFor(rules, category),
                  ),
              ],
            )
          else
            for (var index = 0; index < policyCategories.length; index += 2)
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: _DefaultDecisionRow(
                      category: policyCategories[index],
                      decision: defaultDecisionFor(
                        rules,
                        policyCategories[index],
                      ),
                    ),
                  ),
                  SizedBox(width: space.space3),
                  Expanded(
                    child: index + 1 < policyCategories.length
                        ? _DefaultDecisionRow(
                            category: policyCategories[index + 1],
                            decision: defaultDecisionFor(
                              rules,
                              policyCategories[index + 1],
                            ),
                          )
                        : const SizedBox.shrink(),
                  ),
                ],
              ),
        ],
      ),
    );
  }
}

class _DefaultDecisionRow extends StatelessWidget {
  const _DefaultDecisionRow({required this.category, required this.decision});

  final String category;
  final String decision;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final gap = space.space2;

    return Container(
      margin: EdgeInsets.only(bottom: gap),
      padding: EdgeInsets.symmetric(
        horizontal: space.space3,
        vertical: space.space2,
      ),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              policyCategoryLabel(l10n, category),
              style: tokens.typography.label.copyWith(
                color: colors.textPrimary,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          SizedBox(width: space.space2),
          UmbraStatusBadge(
            label: policyDecisionLabel(l10n, decision),
            tone: _decisionTone(decision),
          ),
        ],
      ),
    );
  }
}

class _CategoryFilter extends StatelessWidget {
  const _CategoryFilter({required this.selected, required this.onSelected});

  final String? selected;
  final ValueChanged<String?> onSelected;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;

    return Semantics(
      label: l10n.policyFilterLabel,
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(
          children: [
            _FilterChip(
              key: const ValueKey('policy-filter-all'),
              label: l10n.policyFilterAll,
              selected: selected == null,
              onTap: () => onSelected(null),
            ),
            for (final category in policyCategories) ...[
              SizedBox(width: space.space2),
              _FilterChip(
                key: ValueKey('policy-filter-$category'),
                label: policyCategoryLabel(l10n, category),
                selected: selected == category,
                onTap: () => onSelected(category),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _FilterChip extends StatelessWidget {
  const _FilterChip({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Semantics(
      button: true,
      selected: selected,
      child: Material(
        color: selected ? colors.dusk100 : Colors.transparent,
        borderRadius: BorderRadius.circular(UmbraRadii.full),
        child: InkWell(
          borderRadius: BorderRadius.circular(UmbraRadii.full),
          onTap: onTap,
          child: ConstrainedBox(
            constraints: BoxConstraints(
              minHeight: tokens.sizing.buttonHeight,
              minWidth: tokens.sizing.buttonHeight,
            ),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: space.space4,
                vertical: space.space2,
              ),
              child: Center(
                widthFactor: 1,
                child: Text(
                  label,
                  style: tokens.typography.label.copyWith(
                    color: selected ? colors.dusk900 : colors.textSecondary,
                    fontWeight: selected ? FontWeight.w500 : FontWeight.w400,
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

class _RuleRow extends StatelessWidget {
  const _RuleRow({
    super.key,
    required this.rule,
    required this.scopes,
    required this.locale,
    required this.onTap,
  });

  final PolicyRule rule;
  final PolicyScopes scopes;
  final String locale;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final scope = policyScopeLabel(l10n, rule, scopes);
    final category = policyCategoryLabel(l10n, rule.actionCategory);
    final decision = policyDecisionLabel(l10n, rule.decision);
    final spend = rule.spendLimitCents;
    final quiet = ruleQuietWindow(rule);
    final meta = [
      if (spend != null) l10n.policyRowSpend(formatSpend(spend, locale)),
      quiet == null ? l10n.policyRowNoQuiet : l10n.policyRowQuiet(quiet),
    ].join(' · ');
    final summary = '$scope · $category · $decision · $meta';

    return Semantics(
      button: onTap != null,
      label: l10n.policyRowOpen(summary),
      excludeSemantics: onTap != null,
      child: Material(
        color: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          side: BorderSide(color: colors.border),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: tokens.sizing.buttonHeight),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: space.space4,
                vertical: space.space3,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: space.space2,
                    runSpacing: space.space1,
                    children: [
                      Text(
                        scope,
                        style: tokens.typography.label.copyWith(
                          color: colors.textPrimary,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                      Text(
                        category,
                        style: tokens.typography.body.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                      UmbraStatusBadge(
                        label: decision,
                        tone: _decisionTone(rule.decision),
                      ),
                    ],
                  ),
                  SizedBox(height: space.space1),
                  Text(
                    meta,
                    style: tokens.typography.caption.copyWith(
                      color: colors.textSecondary,
                    ),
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

class _PolicySkeleton extends StatelessWidget {
  const _PolicySkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;

    return Semantics(
      label: l10n.policyLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          const _DefaultPolicyCard(rules: []),
          SizedBox(height: space.space6),
          UmbraListSkeleton(label: l10n.policyLoading, rows: 3),
        ],
      ),
    );
  }
}

class _PolicyFailure extends StatelessWidget {
  const _PolicyFailure({required this.horizontal, required this.onRetry});

  final double horizontal;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.policyLoadError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}

UmbraBadgeTone _decisionTone(String decision) {
  return switch (decision) {
    'allow' => UmbraBadgeTone.success,
    'ask' => UmbraBadgeTone.warning,
    _ => UmbraBadgeTone.danger,
  };
}
