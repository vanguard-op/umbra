import 'package:intl/intl.dart';

import '../../../l10n/app_localizations.dart';

/// The quiet-window shapes Screen 18 declares for the notification preference
/// (`NotificationPreference`, FEAT-012).
enum NotificationQuietState { notSet, equal, overnight, daytime, invalid }

/// A classified quiet-hours pair and the window it describes.
///
/// Both times empty is Not set, equal times carry no window, and a start later
/// than the end wraps midnight. A single empty field or a malformed time is
/// invalid, so the screen can mark the field and disable Save.
class NotificationQuietWindow {
  const NotificationQuietWindow(this.state, {this.start, this.end});

  final NotificationQuietState state;
  final String? start;
  final String? end;

  bool get isValid => state != NotificationQuietState.invalid;
}

/// True when [value] is a 24-hour `HH:MM` local clock time.
bool isValidQuietClock(String value) {
  return RegExp(r'^([01][0-9]|2[0-3]):[0-5][0-9]$').hasMatch(value.trim());
}

/// Classifies the two quiet-hours inputs into the declared state.
NotificationQuietWindow classifyNotificationQuiet(String start, String end) {
  final trimmedStart = start.trim();
  final trimmedEnd = end.trim();
  final startEmpty = trimmedStart.isEmpty;
  final endEmpty = trimmedEnd.isEmpty;
  if (startEmpty && endEmpty) {
    return const NotificationQuietWindow(NotificationQuietState.notSet);
  }
  if (startEmpty || endEmpty) {
    return const NotificationQuietWindow(NotificationQuietState.invalid);
  }
  if (!isValidQuietClock(trimmedStart) || !isValidQuietClock(trimmedEnd)) {
    return const NotificationQuietWindow(NotificationQuietState.invalid);
  }
  if (trimmedStart == trimmedEnd) {
    return NotificationQuietWindow(
      NotificationQuietState.equal,
      start: trimmedStart,
      end: trimmedEnd,
    );
  }
  return NotificationQuietWindow(
    trimmedStart.compareTo(trimmedEnd) > 0
        ? NotificationQuietState.overnight
        : NotificationQuietState.daytime,
    start: trimmedStart,
    end: trimmedEnd,
  );
}

/// Formats one digest hour as a 24-hour label for the hour select.
String formatDigestHour(int hour) => '${hour.toString().padLeft(2, '0')}:00';

/// Formats a quiet-hours picker choice as a 24-hour label.
///
/// Quiet hours always read as 24-hour time, regardless of the device locale,
/// so both pickers and stored values use the same `HH:MM` shape.
String formatQuietClock(int hour, int minute) =>
    '${hour.toString().padLeft(2, '0')}:${minute.toString().padLeft(2, '0')}';

/// Reads a stored `HH:MM` quiet time back into its hour and minute.
///
/// A malformed stored value returns null so the picker opens on its default
/// instead of guessing.
(int hour, int minute)? parseQuietClock(String value) {
  if (!isValidQuietClock(value)) {
    return null;
  }
  final parts = value.trim().split(':');
  return (int.parse(parts[0]), int.parse(parts[1]));
}

/// Formats a passkey registration or last-used time for its row (Screen 18).
String formatPasskeyTimestamp(DateTime value, String locale) {
  return DateFormat.yMMMd(locale).add_jm().format(value.toLocal());
}

/// The case-state label on a report row (Screen 18 Report row).
String reportStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'triaged' => l10n.settingsReportsStatusTriaged,
    'resolved' => l10n.settingsReportsStatusResolved,
    'dismissed' => l10n.settingsReportsStatusDismissed,
    _ => l10n.settingsReportsStatusOpen,
  };
}

/// The reporter-facing outcome text for one case state (Screen 18).
String reportOutcome(AppLocalizations l10n, String status) {
  return switch (status) {
    'triaged' => l10n.settingsReportsOutcomeTriaged,
    'resolved' => l10n.settingsReportsOutcomeResolved,
    'dismissed' => l10n.settingsReportsOutcomeDismissed,
    _ => l10n.settingsReportsOutcomeOpen,
  };
}

/// The category label on a report row (Screen 18).
String reportCategoryLabel(AppLocalizations l10n, String category) {
  return switch (category) {
    'harassment' => l10n.threadReportHarassment,
    'impersonation' => l10n.threadReportImpersonation,
    'sexual' => l10n.threadReportSexual,
    'self_harm' => l10n.threadReportSelfHarm,
    'spam' => l10n.threadReportSpam,
    'privacy' => l10n.threadReportPrivacy,
    _ => l10n.threadReportSafety,
  };
}

/// The filed or resolved time on a report row (Screen 18).
String formatReportTimestamp(DateTime value, String locale) {
  return DateFormat.yMMMd(locale).add_jm().format(value.toLocal());
}
