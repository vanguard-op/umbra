import 'package:flutter/material.dart';

import '../../../core/widgets/umbra_badge.dart';
import '../../../l10n/app_localizations.dart';
import '../data/policy_models.dart';

/// The one label set Screens 12 and 13 share for action categories,
/// decisions, and rule scopes (FEAT-005).
String policyCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'messaging' => l10n.policyCategoryMessaging,
    'scheduling' => l10n.policyCategoryScheduling,
    'purchases' => l10n.policyCategoryPurchases,
    'data_sharing' => l10n.policyCategoryDataSharing,
    _ => category,
  };
}

String policyDecisionLabel(AppLocalizations l10n, String decision) {
  return switch (decision) {
    'allow' => l10n.policyDecisionAllow,
    'ask' => l10n.policyDecisionAsk,
    'block' => l10n.policyDecisionBlock,
    _ => decision,
  };
}

/// The glyph that pairs with a decision so colour never carries meaning alone
/// (`branding.md` Accessibility).
IconData policyDecisionIcon(String decision) {
  return switch (decision) {
    'allow' => Icons.check_circle_outline,
    'ask' => Icons.help_outline,
    'block' => Icons.block_outlined,
    _ => Icons.circle_outlined,
  };
}

UmbraBadgeTone policyDecisionTone(String decision) {
  return switch (decision) {
    'allow' => UmbraBadgeTone.success,
    'ask' => UmbraBadgeTone.warning,
    'block' => UmbraBadgeTone.danger,
    _ => UmbraBadgeTone.neutral,
  };
}

/// The owner-facing name a rule's scope resolves to.
///
/// A removed friendship or group keeps the rule readable without inventing a
/// name the social graph no longer carries (Screen 12 `policyScopeRemoved`).
String policyScopeLabel(
  AppLocalizations l10n,
  PolicyRule rule,
  PolicyScopes scopes,
) {
  final scopeId = rule.scopeId;
  return switch (rule.scopeType) {
    'global' => l10n.policyScopeEveryone,
    'category' => l10n.policyScopeCategory,
    'relationship' =>
      scopeId != null && scopes.friendships[scopeId] != null
          ? scopes.friendships[scopeId]!
          : l10n.policyScopeRemoved,
    'group' =>
      scopeId != null && scopes.groups[scopeId] != null
          ? l10n.policyScopeGroup(scopes.groups[scopeId]!)
          : l10n.policyScopeRemoved,
    _ => l10n.policyScopeRemoved,
  };
}

/// The compact one-line identifier a row's accessible label names.
String policyRuleSummary(
  AppLocalizations l10n,
  PolicyRule rule,
  PolicyScopes scopes,
) {
  final category = policyCategoryLabel(l10n, rule.actionCategory);
  final decision = policyDecisionLabel(l10n, rule.decision);
  final scope = policyScopeLabel(l10n, rule, scopes);
  return '$category, $scope, $decision';
}
