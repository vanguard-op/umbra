import 'package:intl/intl.dart';

import 'policy_models.dart';

/// The action categories a rule governs, in the order Screens 12 and 13
/// present them (FEAT-005).
const policyCategories = <String>[
  'messaging',
  'scheduling',
  'purchases',
  'data_sharing',
];

/// The documented fallback when no rule matches (FEAT-005).
///
/// The policy service seeds these as account-wide rules; the default card still
/// shows them for a category whose seeded default was removed, because the
/// resolver answers the same way.
const defaultPolicyDecisions = <String, String>{
  'messaging': 'allow',
  'scheduling': 'allow',
  'purchases': 'ask',
  'data_sharing': 'block',
};

/// Scope precedence mirrored from the policy resolver: a narrower scope wins.
const _scopePrecedence = <String, int>{
  'relationship': 4,
  'group': 3,
  'category': 2,
  'global': 1,
};

/// The account-wide decision for one category, falling back to the documented
/// default (Screen 12 default policy card).
String defaultDecisionFor(Iterable<PolicyRule> rules, String category) {
  for (final rule in rules) {
    if (rule.scopeType == 'global' && rule.actionCategory == category) {
      return rule.decision;
    }
  }
  return defaultPolicyDecisions[category] ?? 'ask';
}

/// The narrower rule that already covers the same action category, so the
/// editor can explain that it wins over the rule being written (Screen 13
/// Conflict state).
PolicyRule? moreSpecificRule(
  Iterable<PolicyRule> rules, {
  required String currentId,
  required String scopeType,
  required String actionCategory,
}) {
  final rank = _scopePrecedence[scopeType] ?? 0;
  for (final rule in rules) {
    if (rule.id == currentId || rule.actionCategory != actionCategory) {
      continue;
    }
    if ((_scopePrecedence[rule.scopeType] ?? 0) > rank) {
      return rule;
    }
  }
  return null;
}

/// True when the value is a 24-hour `HH:MM` local clock time.
bool isValidClock(String value) {
  return RegExp(r'^([01][0-9]|2[0-3]):[0-5][0-9]$').hasMatch(value);
}

/// The four quiet-hours states Screen 13 declares, plus the in-range daytime
/// window that needs no special note.
enum QuietState { notSet, equal, overnight, daytime, invalid }

/// A classified quiet-hours pair.
///
/// A single empty field, a malformed time, or mismatched emptiness is invalid;
/// equal times carry no window, and a start later than the end wraps midnight
/// (FEAT-005).
class QuietWindow {
  const QuietWindow(this.state, {this.window});

  final QuietState state;

  /// `HH:MM–HH:MM` when the window is complete and well formed.
  final String? window;

  bool get isValid => state != QuietState.invalid;
}

QuietWindow classifyQuietWindow(String start, String end) {
  final startEmpty = start.trim().isEmpty;
  final endEmpty = end.trim().isEmpty;
  if (startEmpty && endEmpty) {
    return const QuietWindow(QuietState.notSet);
  }
  if (startEmpty || endEmpty) {
    return const QuietWindow(QuietState.invalid);
  }
  if (!isValidClock(start) || !isValidClock(end)) {
    return const QuietWindow(QuietState.invalid);
  }
  if (start == end) {
    return const QuietWindow(QuietState.equal);
  }
  return QuietWindow(
    start.compareTo(end) > 0 ? QuietState.overnight : QuietState.daytime,
    window: '$start–$end',
  );
}

/// The window a rule row summarises, or null when the rule carries no window.
String? ruleQuietWindow(PolicyRule rule) {
  final start = rule.quietStart;
  final end = rule.quietEnd;
  if (start == null || end == null) {
    return null;
  }
  final quiet = classifyQuietWindow(start, end);
  if (quiet.state == QuietState.invalid ||
      quiet.state == QuietState.notSet ||
      quiet.state == QuietState.equal) {
    return null;
  }
  return quiet.window;
}

/// Formats an integer number of cents as a purchase amount (Screen 12 row
/// summary).
String formatSpend(int cents, String locale) {
  final format = NumberFormat.currency(
    locale: locale,
    name: 'USD',
    symbol: r'$',
    decimalDigits: 2,
  );
  return format.format(cents / 100);
}
