import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/policy_format.dart';
import '../../data/policy_models.dart';
import '../policy_labels.dart';

/// The Screen 12 default decision per action category.
///
/// This is the screen's visual focus: four calm rows where the decision owns
/// the type scale and everything else recedes. The card reads the account-wide
/// rule for each category and falls back to the documented default when none
/// exists (FEAT-005).
class DefaultPolicyCard extends StatelessWidget {
  const DefaultPolicyCard({super.key, required this.rules});

  final List<PolicyRule> rules;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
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
            l10n.policyDefaultsHeading,
            style: type.heading1.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space2),
          Text(
            l10n.policyDefaultsBody,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space5),
          for (var index = 0; index < policyCategories.length; index++) ...[
            if (index > 0)
              Divider(height: spacing.space4, color: colors.border),
            _DefaultDecisionRow(
              category: policyCategories[index],
              decision: defaultDecisionFor(rules, policyCategories[index]),
            ),
          ],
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
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final categoryLabel = policyCategoryLabel(l10n, category);
    final decisionLabel = policyDecisionLabel(l10n, decision);

    return Semantics(
      container: true,
      label: '$categoryLabel — $decisionLabel',
      child: ExcludeSemantics(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Expanded(
              child: Text(
                categoryLabel,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
            ),
            SizedBox(width: spacing.space3),
            Flexible(
              child: Text(
                decisionLabel,
                textAlign: TextAlign.end,
                style: type.heading2.copyWith(color: colors.dusk700),
              ),
            ),
            SizedBox(width: spacing.space2),
            Icon(
              policyDecisionIcon(decision),
              size: sizing.iconLg,
              color: colors.dusk700,
            ),
          ],
        ),
      ),
    );
  }
}
