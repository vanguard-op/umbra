import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../home/data/home_models.dart';
import '../../home/presentation/home_format.dart';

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
    _ => l10n.activityStatusPending,
  };
}

/// The badge tone for an action lifecycle state. Colour always travels with
/// the label and glyph, never alone.
UmbraBadgeTone actionStatusTone(String status) {
  return switch (status) {
    'executed' => UmbraBadgeTone.success,
    'failed' || 'cancelled' => UmbraBadgeTone.danger,
    'denied' => UmbraBadgeTone.warning,
    'undone' => UmbraBadgeTone.neutral,
    _ => UmbraBadgeTone.info,
  };
}

IconData actionStatusIcon(String status) {
  return switch (status) {
    'executed' => Icons.check_circle_outline,
    'failed' || 'cancelled' => Icons.error_outline,
    'denied' => Icons.block,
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
    _ => l10n.actionDetailServiceNone,
  };
}

/// The provider-facing name used in recovery copy.
String actionServiceName(AppLocalizations l10n, String service) {
  return switch (service) {
    'email' => l10n.actionDetailServiceEmail,
    'calendar' => l10n.actionDetailServiceCalendar,
    _ => l10n.actionDetailServiceNone,
  };
}

/// The undo confirmation body, with a neutral wording when no provider is
/// involved so the sentence never reads "in No external service".
String actionUndoBody(AppLocalizations l10n, ActionEntity action) {
  return action.targetService == 'none'
      ? l10n.actionDetailUndoBodyNoService
      : l10n.actionDetailUndoBody(
          actionServiceName(l10n, action.targetService),
        );
}

String actionUndoRecovery(AppLocalizations l10n, ActionEntity action) {
  return action.targetService == 'none'
      ? l10n.actionDetailUndoRecoveryNoService
      : l10n.actionDetailUndoRecovery(
          actionServiceName(l10n, action.targetService),
        );
}

String actionManualPath(AppLocalizations l10n, ActionEntity action) {
  return action.targetService == 'none'
      ? l10n.actionDetailManualPathNoService
      : l10n.actionDetailManualPath(
          actionServiceName(l10n, action.targetService),
        );
}

/// The time an action was proposed or completed, in the owner's locale.
String actionTimeLabel(AppLocalizations l10n, DateTime time) {
  return DateFormat.yMMMd(
    l10n.localeName,
  ).add_jm().format(time.toLocal());
}

/// Whether a free-text query matches the action's description or category.
bool actionMatchesQuery(
  AppLocalizations l10n,
  ActionEntity action,
  String query,
) {
  final needle = query.trim().toLowerCase();
  if (needle.isEmpty) {
    return true;
  }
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
  final ordered = [...approvals]..sort(
    (first, second) => second.createdAt.compareTo(first.createdAt),
  );
  return ordered.first;
}
