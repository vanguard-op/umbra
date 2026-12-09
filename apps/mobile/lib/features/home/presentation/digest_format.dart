import 'package:intl/intl.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

import '../../../l10n/app_localizations.dart';
import '../data/digest_models.dart';
import '../data/digest_schedule.dart';
import 'home_format.dart';

/// Formatting and copy rules for Screen 27 and Home's digest card (FEAT-012).
///
/// The documents state data and states, not wording; these helpers keep the
/// time-zone, ordering, and status decisions out of the widgets so both
/// surfaces read the same value for the same digest.

/// The period the digest covers, with both ends in the owner's zone.
String digestPeriodLabel(
  AppLocalizations l10n,
  DigestView digest,
  String timeZone,
) {
  final start = formatInZone(digest.periodStart, l10n.localeName, timeZone);
  final end = formatInZone(digest.periodEnd, l10n.localeName, timeZone);
  return l10n.digestPeriod(start, end);
}

/// When the digest was built, in the owner's zone.
String digestBuiltLabel(
  AppLocalizations l10n,
  DigestView digest,
  String timeZone,
) {
  final built = formatInZone(digest.generatedAt, l10n.localeName, timeZone);
  return l10n.digestBuilt(built);
}

/// The date-only label an earlier digest shows in the selector.
String digestEarlierLabel(
  AppLocalizations l10n,
  DigestView digest,
  String timeZone,
) {
  final start = formatDayInZone(digest.periodStart, l10n.localeName, timeZone);
  return l10n.digestEarlierPeriod(start);
}

/// The next scheduled digest, or the off copy when no hour is saved.
String digestNextDueLabel(
  AppLocalizations l10n,
  DigestPreference preference,
  String timeZone,
  DateTime now,
) {
  final next = nextDigestBoundary(
    now: now,
    digestHour: preference.digestHour,
    timeZone: timeZone,
  );
  if (next == null) {
    return l10n.digestNextDueOff;
  }
  return l10n.digestNextDue(
    formatInZone(next, l10n.localeName, timeZone),
  );
}

/// The category name a group header and an item row show.
String digestCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'pending_approval' => l10n.digestCategoryPendingApproval,
    'resolved_thread' => l10n.digestCategoryResolvedThread,
    'executed_action' => l10n.digestCategoryExecutedAction,
    'unfinished' => l10n.digestCategoryUnfinished,
    _ => l10n.digestCategoryUnfinished,
  };
}

/// The action status a digest row names after its service.
String digestActionStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'executed' => l10n.digestStatusExecuted,
    'failed' => l10n.digestStatusFailed,
    'undone' => l10n.digestStatusUndone,
    'cancelled' => l10n.digestStatusCancelled,
    'denied' => l10n.digestStatusDenied,
    'authenticating' => l10n.digestStatusAuthenticating,
    'approved' => l10n.digestStatusApproved,
    _ => l10n.digestStatusProposed,
  };
}

/// The row's title: the other participant for a thread, or the action's
/// description. A gone item names that it is unavailable instead.
String digestRowTitle(AppLocalizations l10n, DigestRow row) {
  if (row.state == DigestRowState.gone) {
    return l10n.digestRowGone;
  }
  if (row.state == DigestRowState.failed) {
    return l10n.digestRowLoadFailed;
  }
  if (row.item.targetType == 'thread') {
    final name = row.name?.trim() ?? '';
    if (name.isNotEmpty) {
      return name;
    }
    return row.threadKind == 'owner_shadow'
        ? l10n.digestRowYourShadow
        : l10n.digestThreadFallback;
  }
  final description = row.actionDescription?.trim() ?? '';
  return description.isEmpty ? l10n.digestActionFallback : description;
}

/// The row's supporting line: its category, and for an action its service and
/// result, or for a thread the shadow or pause it carries.
String digestRowSupporting(AppLocalizations l10n, DigestRow row) {
  if (row.state == DigestRowState.gone) {
    return digestCategoryLabel(l10n, row.item.category);
  }
  if (row.state == DigestRowState.failed) {
    return l10n.digestRetryHint;
  }
  if (row.item.targetType == 'thread') {
    final category = digestCategoryLabel(l10n, row.item.category);
    if (row.threadKind == 'owner_shadow') {
      return l10n.digestThreadWithShadow(category);
    }
    return category;
  }
  final service = row.targetService?.trim() ?? '';
  final status = digestActionStatusLabel(l10n, row.actionStatus ?? '');
  final result = service.isEmpty
      ? status
      : l10n.digestActionResult(service, status);
  final reason = row.failureReason?.trim() ?? '';
  return reason.isEmpty ? result : l10n.digestActionFailure(result, reason);
}

/// The row's right-aligned metadata. A waiting approval names how long it has
/// waited; every other row names when the activity happened.
String digestRowMeta(
  AppLocalizations l10n,
  DigestRow row,
  DateTime now,
) {
  final occurredAt = row.item.occurredAt;
  if (row.item.category == 'pending_approval') {
    final waited = now.isAfter(occurredAt)
        ? now.difference(occurredAt)
        : Duration.zero;
    return l10n.digestWaited(digestDurationLabel(l10n, waited));
  }
  return relativePast(l10n, occurredAt, now);
}

/// True when a waiting approval has waited more than a day (Screen 27 Stale).
bool digestApprovalStale(DigestRow row, DateTime now) {
  if (row.item.category != 'pending_approval') {
    return false;
  }
  return now.difference(row.item.occurredAt) > const Duration(hours: 24);
}

/// A compact duration for a stale approval's row metadata.
///
/// The row's metadata shares one line with a title at every text scale, so it
/// stays short: 2d, 26h, or 15m rather than a spelled-out count.
String digestDurationLabel(AppLocalizations l10n, Duration waited) {
  if (waited.inHours >= 24) {
    return l10n.digestShortDays(waited.inDays);
  }
  if (waited.inHours >= 1) {
    return l10n.digestShortHours(waited.inHours);
  }
  final minutes = waited.inMinutes < 1 ? 1 : waited.inMinutes;
  return l10n.digestShortMinutes(minutes);
}

/// The Screen 15 location that opens the action log over the digest's period
/// (Screen 27 Full action log link).
///
/// Screen 15 persists a custom range in its query as inclusive calendar days,
/// so the digest's two ends map to the days they fall on in the owner's zone.
String digestActionLogLocation(DigestView digest, String timeZone) {
  final start = _dateKey(_zoneTime(digest.periodStart, timeZone));
  final end = _dateKey(_zoneTime(digest.periodEnd, timeZone));
  return Uri(
    path: '/activity',
    queryParameters: {'range': 'custom', 'start': start, 'end': end},
  ).toString();
}

/// Formats a UTC instant in the owner's zone with the date and clock time.
String formatInZone(DateTime utc, String locale, String timeZone) {
  final local = _zoneTime(utc, timeZone);
  return DateFormat.yMMMd(locale).add_jm().format(local);
}

/// Formats a UTC instant in the owner's zone as a date only.
String formatDayInZone(DateTime utc, String locale, String timeZone) {
  final local = _zoneTime(utc, timeZone);
  return DateFormat.yMMMd(locale).format(local);
}

DateTime _zoneTime(DateTime utc, String timeZone) {
  if (!tz.timeZoneDatabase.isInitialized) {
    tz_data.initializeTimeZones();
  }
  tz.Location location;
  try {
    location = tz.getLocation(timeZone);
  } catch (_) {
    location = tz.UTC;
  }
  return tz.TZDateTime.from(utc.toUtc(), location);
}

String _dateKey(DateTime value) {
  final month = value.month.toString().padLeft(2, '0');
  final day = value.day.toString().padLeft(2, '0');
  return '${value.year}-$month-$day';
}
