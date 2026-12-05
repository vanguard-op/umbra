import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../../../core/api/api_failure.dart';
import '../../../l10n/app_localizations.dart';

/// Pure presentation helpers for Screen 8.
///
/// Dates, numbers, and currency go through the platform locale APIs
/// (`docs/Umbra/branding.md` Internationalization), and every failure maps to a
/// screen-owned sentence so no provider message reaches the owner.
String formatThreadMessageTime(BuildContext context, DateTime value) {
  final local = value.toLocal();
  return MaterialLocalizations.of(context).formatTimeOfDay(
    TimeOfDay.fromDateTime(local),
    alwaysUse24HourFormat: MediaQuery.alwaysUse24HourFormatOf(context),
  );
}

String formatThreadDateTime(BuildContext context, DateTime value) {
  final local = value.toLocal();
  final date = MaterialLocalizations.of(context).formatMediumDate(local);
  final time = formatThreadMessageTime(context, value);
  return '$date, $time';
}

String formatThreadCost(int costCents, String locale) {
  if (costCents <= 0) {
    return '';
  }
  final currency = locale.startsWith('en-GB') ? 'GBP' : 'USD';
  return NumberFormat.simpleCurrency(
    locale: locale,
    name: currency,
  ).format(costCents / 100);
}

String formatThreadSeverity(double? severity, String locale) {
  if (severity == null || !severity.isFinite) {
    return '';
  }
  return NumberFormat.percentPattern(locale).format(severity);
}

String threadHoldCategoryLabel(AppLocalizations l10n, String? category) {
  switch (category) {
    case 'self_harm':
      return l10n.threadHoldSelfHarm;
    case 'violence':
      return l10n.threadHoldViolence;
    case 'sexual':
      return l10n.threadHoldSexual;
    case 'coercion':
      return l10n.threadHoldCoercion;
    case 'unclassified':
      return l10n.threadHoldUnclassified;
    default:
      return l10n.threadGenericCategory;
  }
}

String threadHoldStatusLabel(AppLocalizations l10n, String status) {
  switch (status) {
    case 'blocked':
      return l10n.threadBlocked;
    case 'cleared':
      return l10n.threadCleared;
    default:
      return l10n.threadHeld;
  }
}

String threadRiskLabel(AppLocalizations l10n, String riskLevel) {
  switch (riskLevel) {
    case 'low':
      return l10n.threadApprovalRiskLow;
    case 'high':
      return l10n.threadApprovalRiskHigh;
    default:
      return l10n.threadApprovalRiskMedium;
  }
}

String threadActionCategoryLabel(AppLocalizations l10n, String category) {
  switch (category) {
    case 'messaging':
      return l10n.threadActionMessaging;
    case 'purchase':
      return l10n.threadActionPurchase;
    case 'data_share':
      return l10n.threadActionDataShare;
    default:
      return l10n.threadActionScheduling;
  }
}

String threadReportCategoryLabel(AppLocalizations l10n, String category) {
  switch (category) {
    case 'impersonation':
      return l10n.threadReportImpersonation;
    case 'sexual':
      return l10n.threadReportSexual;
    case 'self_harm':
      return l10n.threadReportSelfHarm;
    case 'spam':
      return l10n.threadReportSpam;
    case 'privacy':
      return l10n.threadReportPrivacy;
    default:
      return l10n.threadReportHarassment;
  }
}

String threadFailureMessage(AppLocalizations l10n, ApiFailure failure) {
  if (failure is UnauthorizedFailure) {
    return l10n.threadActionSignedOut;
  }
  if (failure is ForbiddenFailure) {
    return l10n.threadActionForbidden;
  }
  if (failure is ConflictFailure) {
    return l10n.threadActionConflict;
  }
  if (failure is NotFoundFailure) {
    return l10n.threadActionNotFound;
  }
  if (failure is NetworkFailure || failure is ServerFailure) {
    return l10n.threadActionOffline;
  }
  if (failure is ValidationFailure) {
    return l10n.threadActionValidation;
  }
  if (failure is RateLimitedFailure) {
    return l10n.threadActionRateLimited;
  }
  return l10n.threadActionGeneric;
}
