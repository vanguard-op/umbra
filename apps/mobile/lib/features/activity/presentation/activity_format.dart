import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../home/data/home_models.dart';
import '../../home/presentation/home_format.dart';
import '../data/activity_models.dart';

/// Labels and formatting shared by Screens 15 and 16.
///
/// The category, risk, cost, and relative-time wording is the same one the
/// thread and home surfaces use, so those helpers are reused instead of being
/// restated here. Only the action lifecycle and target-service vocabulary is
/// new.

String actionStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'executed' => l10n.activityStatusExecuted,
    'failed' || 'cancelled' => l10n.activityStatusFailed,
    'undone' => l10n.activityStatusUndone,
    'denied' => l10n.activityStatusDenied,
    'authenticating' => l10n.activityStatusAuthenticating,
    _ => l10n.activityStatusPending,
  };
}

/// The Screen 15 status filter label, including the All option.
String actionStatusFilterLabel(
  AppLocalizations l10n,
  ActionStatusFilter status,
) {
  return switch (status) {
    ActionStatusFilter.all => l10n.activityFilterAll,
    ActionStatusFilter.pending => l10n.activityStatusPending,
    ActionStatusFilter.executed => l10n.activityStatusExecuted,
    ActionStatusFilter.failed => l10n.activityStatusFailed,
    ActionStatusFilter.undone => l10n.activityStatusUndone,
  };
}

/// The Screen 15 category filter label, including the All option.
String actionCategoryFilterLabel(
  AppLocalizations l10n,
  ActionCategoryFilter category,
) {
  final value = category.value;
  return value == null
      ? l10n.activityFilterAll
      : actionCategoryLabel(l10n, value);
}

/// The badge tone for an action lifecycle state. Colour always travels with
/// the label and glyph, never alone.
UmbraBadgeTone actionStatusTone(String status) {
  return switch (status) {
    'executed' => UmbraBadgeTone.success,
    'failed' || 'cancelled' => UmbraBadgeTone.danger,
    'denied' => UmbraBadgeTone.warning,
    'authenticating' => UmbraBadgeTone.warning,
    'undone' => UmbraBadgeTone.neutral,
    _ => UmbraBadgeTone.info,
  };
}

IconData actionStatusIcon(String status) {
  return switch (status) {
    'executed' => Icons.check_circle_outline,
    'failed' || 'cancelled' => Icons.error_outline,
    'denied' => Icons.block,
    'authenticating' => Icons.credit_card_outlined,
    'undone' => Icons.undo,
    _ => Icons.schedule,
  };
}

IconData actionCategoryIcon(String category) {
  return switch (category) {
    'scheduling' => Icons.calendar_month_outlined,
    'purchase' => Icons.shopping_bag_outlined,
    'data_share' => Icons.share_outlined,
    _ => Icons.mail_outline,
  };
}

String actionServiceLabel(AppLocalizations l10n, String service) {
  return switch (service) {
    'email' => l10n.actionDetailServiceEmail,
    'calendar' => l10n.actionDetailServiceCalendar,
    'stripe' => l10n.actionDetailServiceStripe,
    _ => l10n.actionDetailServiceNone,
  };
}

/// The provider-facing name used in recovery copy.
String actionServiceName(AppLocalizations l10n, String service) {
  return switch (service) {
    'email' => l10n.actionDetailServiceEmail,
    'calendar' => l10n.actionDetailServiceCalendar,
    'stripe' => l10n.actionDetailServiceStripe,
    _ => l10n.actionDetailServiceNone,
  };
}

/// The amount in the currency the action actually charges.
///
/// A purchase carries its ISO 4217 currency in its parameters; every other
/// category has no charge of its own and falls back to the shared cost label.
String actionAmountLabel(AppLocalizations l10n, ActivityAction record) {
  final parameters = record.parameters;
  if (parameters is PurchaseParameters) {
    return purchaseAmountLabel(l10n, parameters);
  }
  return costLabel(l10n, record.action.costCents);
}

/// Formats a purchase amount with the currency its plan names.
String purchaseAmountLabel(AppLocalizations l10n, PurchaseParameters purchase) {
  try {
    return NumberFormat.simpleCurrency(
      locale: l10n.localeName,
      name: purchase.currency,
    ).format(purchase.amountCents / 100);
  } catch (_) {
    // A malformed currency must not blank the amount the owner is deciding on.
    return costLabel(l10n, purchase.amountCents);
  }
}

/// The merchant named by a purchase plan, when the read projected parameters.
String? actionMerchant(ActivityAction record) {
  final parameters = record.parameters;
  return parameters is PurchaseParameters ? parameters.merchant : null;
}

/// The undo confirmation body, with a neutral wording when no provider is
/// involved so the sentence never reads "in No external service".
///
/// A Stripe purchase is refunded in full to the original payment method, so the
/// copy names the charge being reversed rather than a generic change.
String actionUndoBody(AppLocalizations l10n, ActivityAction record) {
  final action = record.action;
  if (action.category == 'purchase') {
    return l10n.actionDetailRefundBody(actionAmountLabel(l10n, record));
  }
  return action.targetService == 'none'
      ? l10n.actionDetailUndoBodyNoService
      : l10n.actionDetailUndoBody(
          actionServiceName(l10n, action.targetService),
        );
}

/// The recovery note after a rejected reversal. A refused refund names the
/// merchant and the card issuer, which is the only remaining path (FEAT-006).
String actionUndoRecovery(AppLocalizations l10n, ActivityAction record) {
  final action = record.action;
  if (action.category == 'purchase') {
    final merchant = actionMerchant(record);
    return merchant == null
        ? l10n.actionDetailRefundRecoveryNoMerchant
        : l10n.actionDetailRefundRecovery(merchant);
  }
  return action.targetService == 'none'
      ? l10n.actionDetailUndoRecoveryNoService
      : l10n.actionDetailUndoRecovery(
          actionServiceName(l10n, action.targetService),
        );
}

/// The manual path when the provider will not reverse the action. Stripe has
/// no in-product path once a payment is not refundable, so the owner is sent to
/// the merchant or card issuer (Screen 16 Not Reversible).
String actionManualPath(AppLocalizations l10n, ActivityAction record) {
  final action = record.action;
  if (action.category == 'purchase') {
    final merchant = actionMerchant(record);
    return merchant == null
        ? l10n.actionDetailRefundManualPathNoMerchant
        : l10n.actionDetailRefundManualPath(merchant);
  }
  return action.targetService == 'none'
      ? l10n.actionDetailManualPathNoService
      : l10n.actionDetailManualPath(
          actionServiceName(l10n, action.targetService),
        );
}

/// The undo section headline for a reversal the provider refuses.
String actionUnavailableLabel(AppLocalizations l10n, ActivityAction record) =>
    record.action.category == 'purchase'
    ? l10n.actionDetailRefundUnavailable
    : l10n.actionDetailUndoUnavailable;

/// The primary reversal label: a purchase is refunded, not undone.
String actionReversalLabel(AppLocalizations l10n, ActivityAction record) =>
    record.action.category == 'purchase'
    ? l10n.actionDetailRefundAction
    : l10n.actionDetailUndo;

String actionReversalProgressLabel(
  AppLocalizations l10n,
  ActivityAction record,
) => record.action.category == 'purchase'
    ? l10n.actionDetailRefunding
    : l10n.actionDetailUndoing;

String actionReversalTitle(AppLocalizations l10n, ActivityAction record) =>
    record.action.category == 'purchase'
    ? l10n.actionDetailRefundTitle
    : l10n.actionDetailUndoTitle;

String actionReversalConfirmLabel(
  AppLocalizations l10n,
  ActivityAction record,
) => record.action.category == 'purchase'
    ? l10n.actionDetailRefundConfirm
    : l10n.actionDetailUndoConfirm;

String actionReversalSucceededLabel(
  AppLocalizations l10n,
  ActivityAction record,
) => record.action.category == 'purchase'
    ? l10n.actionDetailRefundSucceeded
    : l10n.actionDetailUndoSucceeded;

String actionReversalFailedLabel(
  AppLocalizations l10n,
  ActivityAction record,
) => record.action.category == 'purchase'
    ? l10n.actionDetailRefundFailed
    : l10n.actionDetailUndoFailed;

/// The already-reversed line; a refunded purchase reads as a refund.
String actionAlreadyReversedLabel(
  AppLocalizations l10n,
  ActivityAction record,
) => record.action.category == 'purchase'
    ? l10n.actionDetailRefunded
    : l10n.actionDetailAlreadyUndone;

/// A one-line plan summary for a version snapshot.
String actionParameterSummary(
  AppLocalizations l10n,
  ActionParameters parameters,
) {
  return switch (parameters) {
    MessagingParameters(:final subject) => subject,
    SchedulingParameters(:final title) => title,
    PurchaseParameters(:final merchant) => merchant,
    DataShareParameters(:final recipient) => recipient,
  };
}

String actionVersionSourceLabel(AppLocalizations l10n, String source) =>
    source == 'approved'
    ? l10n.actionDetailVersionApproved
    : l10n.actionDetailVersionProposed;

String actionVersionAmountLabel(AppLocalizations l10n, ActionVersion version) =>
    version.parameters is PurchaseParameters
    ? purchaseAmountLabel(l10n, version.parameters as PurchaseParameters)
    : costLabel(l10n, version.costCents);

/// The time an action was proposed or completed, in the owner's locale.
String actionTimeLabel(AppLocalizations l10n, DateTime time) {
  return DateFormat.yMMMd(l10n.localeName).add_jm().format(time.toLocal());
}

/// The Screen 15 date filter's pill label.
///
/// A custom range shows the days it applies, so the selected pill names the
/// window without opening the picker again.
String actionDateRangeLabel(AppLocalizations l10n, ActionDateRange range) {
  return switch (range.preset) {
    ActionDatePreset.allTime => l10n.activityFilterDateAll,
    ActionDatePreset.today => l10n.activityFilterDateToday,
    ActionDatePreset.last7Days => l10n.activityFilterDateLast7,
    ActionDatePreset.last30Days => l10n.activityFilterDateLast30,
    ActionDatePreset.custom => l10n.activityFilterDateCustomRange(
      DateFormat.MMMd(l10n.localeName).format(range.start!),
      DateFormat.MMMd(l10n.localeName).format(range.end!),
    ),
  };
}

/// The applied range as a phrase for the Screen 15 No matches copy.
///
/// The body needs a preposition the dates can follow ("Nothing in the last 7
/// days", "Nothing between December 1 and December 5"), which a plain label
/// cannot supply. The year is named only when the range leaves this one, so the
/// common custom range stays short.
String actionDateRangePhrase(
  AppLocalizations l10n,
  ActionDateRange range, {
  required DateTime now,
}) {
  return switch (range.preset) {
    ActionDatePreset.allTime => l10n.activityDateRangeAllTime,
    ActionDatePreset.today => l10n.activityDateRangeToday,
    ActionDatePreset.last7Days => l10n.activityDateRangeLast7,
    ActionDatePreset.last30Days => l10n.activityDateRangeLast30,
    ActionDatePreset.custom => l10n.activityDateRangeCustom(
      _rangeDate(l10n, range.start!, now),
      _rangeDate(l10n, range.end!, now),
    ),
  };
}

String _rangeDate(AppLocalizations l10n, DateTime day, DateTime now) {
  final local = day.toLocal();
  return local.year == now.toLocal().year
      ? DateFormat.MMMMd(l10n.localeName).format(local)
      : DateFormat.yMMMd(l10n.localeName).format(local);
}

/// Whether a free-text query matches the action's description or category.
bool actionMatchesQuery(
  AppLocalizations l10n,
  ActivityAction record,
  String query,
) {
  final needle = query.trim().toLowerCase();
  if (needle.isEmpty) {
    return true;
  }
  final action = record.action;
  final category = actionCategoryLabel(l10n, action.category).toLowerCase();
  return action.description.toLowerCase().contains(needle) ||
      category.contains(needle);
}

String approvalStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'approved' => l10n.approvalStatusApproved,
    'denied' => l10n.approvalStatusDenied,
    'expired' => l10n.approvalStatusExpired,
    _ => l10n.approvalStatusPending,
  };
}

UmbraBadgeTone approvalStatusTone(String status) {
  return switch (status) {
    'approved' => UmbraBadgeTone.success,
    'denied' => UmbraBadgeTone.danger,
    'expired' => UmbraBadgeTone.warning,
    _ => UmbraBadgeTone.info,
  };
}

/// The latest approval decides what the policy card summarises; the full list
/// follows as history.
ApprovalEntity? latestApproval(List<ApprovalEntity> approvals) {
  if (approvals.isEmpty) {
    return null;
  }
  final ordered = [...approvals]
    ..sort((first, second) => second.createdAt.compareTo(first.createdAt));
  return ordered.first;
}
