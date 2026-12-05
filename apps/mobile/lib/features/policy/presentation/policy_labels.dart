import '../../../l10n/app_localizations.dart';
import '../data/policy_models.dart';

/// Screen 12 and 13 labels resolved from the launch locale.
///
/// The contract and the policy resolver speak in enum values; the widgets speak
/// in the owner's language. Keeping the mapping here means a row, the default
/// card, and the editor summary name a category or decision identically.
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

/// Names the scope a rule applies to, degrading a removed friend or group the
/// same way Screen 12 does.
String policyScopeLabel(
  AppLocalizations l10n,
  PolicyRule rule,
  PolicyScopes scopes,
) {
  if (rule.scopeType == 'global') {
    return l10n.policyScopeEveryone;
  }
  if (rule.scopeType == 'category') {
    return l10n.policyScopeCategory;
  }
  final scopeId = rule.scopeId;
  if (scopeId == null) {
    return l10n.policyScopeRemoved;
  }
  if (rule.scopeType == 'group') {
    final name = scopes.groups[scopeId];
    return name == null ? l10n.policyScopeRemoved : l10n.policyScopeGroup(name);
  }
  return scopes.friendships[scopeId] ?? l10n.policyScopeRemoved;
}
