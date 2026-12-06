import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/policy_format.dart';
import '../../data/policy_models.dart';
import '../policy_labels.dart';

/// One rule in the Screen 12 list.
///
/// The category names the row, the scope and limits support it, and the
/// decision badge closes it. Opening the row is disabled while the screen is
/// offline (Screen 12 Offline).
class PolicyRuleRow extends StatelessWidget {
  const PolicyRuleRow({
    super.key,
    required this.rule,
    required this.scopes,
    required this.locale,
    this.onTap,
  });

  final PolicyRule rule;
  final PolicyScopes scopes;
  final String locale;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final category = policyCategoryLabel(l10n, rule.actionCategory);
    final scope = policyScopeLabel(l10n, rule, scopes);
    final decision = policyDecisionLabel(l10n, rule.decision);
    final spend = rule.spendLimitCents;
    final quiet = ruleQuietWindow(rule);
    final semanticSummary = [
      policyRuleSummary(l10n, rule, scopes),
      if (spend != null) l10n.policyRowSpend(formatSpend(spend, locale)),
      if (quiet != null) l10n.policyRowQuiet(quiet),
    ].join('. ');

    return Semantics(
      button: onTap != null,
      enabled: onTap != null,
      label: l10n.policyRowOpen(semanticSummary),
      child: ExcludeSemantics(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Material(
              type: MaterialType.transparency,
              child: InkWell(
                onTap: onTap,
                borderRadius: BorderRadius.circular(UmbraRadii.md),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space3,
                    vertical: spacing.space4,
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              category,
                              style: type.bodyLg.copyWith(
                                color: colors.textPrimary,
                              ),
                            ),
                            SizedBox(height: spacing.space1),
                            Text(
                              scope,
                              style: type.caption.copyWith(
                                color: colors.textSecondary,
                              ),
                            ),
                            if (spend != null || quiet != null) ...[
                              SizedBox(height: spacing.space2),
                              Wrap(
                                spacing: spacing.space3,
                                runSpacing: spacing.space1,
                                children: [
                                  if (spend != null)
                                    _RuleMeta(
                                      icon: Icons.payments_outlined,
                                      label: l10n.policyRowSpend(
                                        formatSpend(spend, locale),
                                      ),
                                    ),
                                  if (quiet != null)
                                    _RuleMeta(
                                      icon: Icons.bedtime_outlined,
                                      label: l10n.policyRowQuiet(quiet),
                                    ),
                                ],
                              ),
                            ],
                          ],
                        ),
                      ),
                      SizedBox(width: spacing.space3),
                      Padding(
                        padding: EdgeInsets.only(top: spacing.space1),
                        child: UmbraBadge(
                          label: decision,
                          tone: policyDecisionTone(rule.decision),
                          icon: policyDecisionIcon(rule.decision),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            Divider(height: spacing.space1, color: colors.border),
          ],
        ),
      ),
    );
  }
}

class _RuleMeta extends StatelessWidget {
  const _RuleMeta({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: sizing.iconSm, color: colors.textSecondary),
        SizedBox(width: spacing.space1),
        Text(label, style: type.caption.copyWith(color: colors.textSecondary)),
      ],
    );
  }
}
