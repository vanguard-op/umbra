import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

/// The owner's digest clock (Screen 27, FEAT-012).
///
/// The digest hour and quiet window are evaluated in the owner's profile time
/// zone, so the "empty day" and "next due" decisions use the same zone the
/// server used to schedule the period. A skipped or repeated local hour follows
/// the schema's rule: a skipped time is read at the first valid minute after
/// the gap, and a repeated time at its first occurrence.

/// The most recent digest boundary that has passed, or null when no hour is
/// set.
///
/// A digests' `periodEnd` equals the boundary it closed, so a latest digest
/// whose period ended before this boundary means the most recent period held no
/// activity and built no digest (Screen 27 Empty day).
DateTime? mostRecentDigestBoundary({
  required DateTime now,
  required int? digestHour,
  required String timeZone,
}) {
  final hour = digestHour;
  if (hour == null) {
    return null;
  }
  final location = _location(timeZone);
  final localNow = tz.TZDateTime.from(now.toUtc(), location);
  var boundary = tz.TZDateTime(
    location,
    localNow.year,
    localNow.month,
    localNow.day,
    hour,
  );
  if (boundary.isAfter(localNow)) {
    boundary = tz.TZDateTime(
      location,
      localNow.year,
      localNow.month,
      localNow.day - 1,
      hour,
    );
  }
  return boundary.toUtc();
}

/// The next digest boundary after [now], or null when the owner has no hour.
DateTime? nextDigestBoundary({
  required DateTime now,
  required int? digestHour,
  required String timeZone,
}) {
  final hour = digestHour;
  if (hour == null) {
    return null;
  }
  final location = _location(timeZone);
  final localNow = tz.TZDateTime.from(now.toUtc(), location);
  var boundary = tz.TZDateTime(
    location,
    localNow.year,
    localNow.month,
    localNow.day,
    hour,
  );
  if (!boundary.isAfter(localNow)) {
    boundary = tz.TZDateTime(
      location,
      localNow.year,
      localNow.month,
      localNow.day + 1,
      hour,
    );
  }
  return boundary.toUtc();
}

/// True when the latest digest is older than the most recent scheduled period,
/// so the app shows the Empty day state beside that last digest.
bool isDigestEmptyDay({
  required DateTime now,
  required DateTime latestPeriodEnd,
  required int? digestHour,
  required String timeZone,
}) {
  final boundary = mostRecentDigestBoundary(
    now: now,
    digestHour: digestHour,
    timeZone: timeZone,
  );
  return boundary != null && latestPeriodEnd.isBefore(boundary);
}

tz.Location _location(String timeZone) {
  if (!tz.timeZoneDatabase.isInitialized) {
    tz_data.initializeTimeZones();
  }
  try {
    return tz.getLocation(timeZone);
  } catch (_) {
    return tz.UTC;
  }
}
