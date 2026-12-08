import 'package:intl/intl.dart';

import '../../../l10n/app_localizations.dart';
import '../data/home_models.dart';

/// Formatting and label rules shared by Screens 6 and 7 (FEAT-004, FEAT-007).
///
/// The documents state data and states, not wording; these helpers keep the
/// relative-time and status decisions out of the widgets so both list surfaces
/// read the same value for the same row.
String homeGreetingLine(AppLocalizations l10n, String? displayName) {
  final name = displayName?.trim() ?? '';
  return name.isEmpty ? l10n.homeGreetingFallback : l10n.homeGreeting(name);
}

/// A compact "time ago" for a thread row or decision card.
String relativePast(AppLocalizations l10n, DateTime time, DateTime now) {
  final delta = now.difference(time);
  if (delta.inMinutes < 1) {
    return l10n.timeJustNow;
  }
  if (delta.inHours < 1) {
    return l10n.timeMinutesAgo(delta.inMinutes);
  }
  if (delta.inDays < 1) {
    return l10n.timeHoursAgo(delta.inHours);
  }
  return l10n.timeDaysAgo(delta.inDays);
}

/// A compact "time until" for a decision expiry.
String relativeFuture(AppLocalizations l10n, DateTime time, DateTime now) {
  final delta = time.difference(now);
  if (delta.inMinutes <= 1) {
    return l10n.timeInMinutes(1);
  }
  if (delta.inHours < 1) {
    return l10n.timeInMinutes(delta.inMinutes);
  }
  if (delta.inDays < 1) {
    return l10n.timeInHours(delta.inHours);
  }
  return l10n.timeInDays(delta.inDays);
}

/// The row's next action, waiting on the owner before anything else
/// (Screen 7 Visual Focus).
String threadRowStatus(AppLocalizations l10n, ThreadListItem item) {
  if (item.waitingForOwner) {
    return l10n.threadStatusWaiting;
  }
  return switch (item.thread.status) {
    'paused' => l10n.threadStatusPaused,
    'closed' => l10n.threadStatusClosed,
    _ => l10n.threadStatusActive,
  };
}

String threadRowName(AppLocalizations l10n, ThreadListItem item) {
  final name = item.counterpart?.displayName.trim() ?? '';
  return name.isEmpty ? l10n.threadFallbackName : name;
}

String threadRowPreview(AppLocalizations l10n, ThreadListItem item) {
  final body = item.lastMessage?.message.body.trim() ?? '';
  return body.isEmpty ? l10n.threadNoMessage : body;
}

/// The category copy used by the decision card and the approval sheet.
String actionCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'scheduling' => l10n.threadActionScheduling,
    'purchase' => l10n.threadActionPurchase,
    'data_share' => l10n.threadActionDataShare,
    _ => l10n.threadActionMessaging,
  };
}

String approvalRiskLabel(AppLocalizations l10n, String riskLevel) {
  return switch (riskLevel) {
    'low' => l10n.threadApprovalRiskLow,
    'high' => l10n.threadApprovalRiskHigh,
    _ => l10n.threadApprovalRiskMedium,
  };
}

/// Formats the contract's integer cents with the locale's currency rules.
String costLabel(AppLocalizations l10n, int cents) {
  if (cents <= 0) {
    return l10n.threadApprovalNoCost;
  }
  return NumberFormat.currency(
    locale: l10n.localeName,
    decimalDigits: 2,
  ).format(cents / 100);
}

/// Formats a pending decision's amount in the currency the list read carries
/// (C-001 PendingDecision.currency), falling back to the locale's currency
/// when the contract omits it. A scheduling action has no amount, so it reads
/// "No cost" (Screen 7 Waiting).
String decisionCostLabel(AppLocalizations l10n, PendingDecision decision) {
  if (decision.costCents <= 0) {
    return l10n.threadApprovalNoCost;
  }
  final code = decision.currency?.trim() ?? '';
  return NumberFormat.currency(
    locale: l10n.localeName,
    name: code.isEmpty ? null : code,
    decimalDigits: 2,
  ).format(decision.costCents / 100);
}

/// Formats the saved digest hour as a local clock time for the Home card.
String digestTimeLabel(AppLocalizations l10n, int hour) {
  return DateFormat.jm(l10n.localeName).format(DateTime(2000, 1, 1, hour));
}
