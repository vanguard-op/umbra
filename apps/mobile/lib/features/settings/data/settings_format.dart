import 'package:intl/intl.dart';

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

/// Formats a passkey registration or last-used time for its row (Screen 18).
String formatPasskeyTimestamp(DateTime value, String locale) {
  return DateFormat.yMMMd(locale).add_jm().format(value.toLocal());
}
