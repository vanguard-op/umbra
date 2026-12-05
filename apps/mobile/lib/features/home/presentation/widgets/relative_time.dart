import 'package:flutter/material.dart';

import '../../../../l10n/app_localizations.dart';

const _minute = Duration(minutes: 1);
const _hour = Duration(hours: 1);
const _day = Duration(days: 1);
const _week = Duration(days: 7);

/// A compact relative time for a thread row or the decision card (Screens 6
/// and 7). Anything older than a week falls back to the platform's short date.
String formatRelativeTime(BuildContext context, DateTime value, DateTime now) {
  final l10n = AppLocalizations.of(context);
  final target = value.toLocal();
  final current = now.toLocal();
  final difference = current.difference(target);

  if (difference.isNegative) {
    final ahead = difference.abs();
    if (ahead < _minute) {
      return l10n.timeJustNow;
    }
    if (ahead < _hour) {
      return l10n.timeInMinutes(ahead.inMinutes);
    }
    if (ahead < _day) {
      return l10n.timeInHours(ahead.inHours);
    }
    if (ahead < _week) {
      return l10n.timeInDays(ahead.inDays);
    }
    return MaterialLocalizations.of(context).formatShortDate(target);
  }
  if (difference < _minute) {
    return l10n.timeJustNow;
  }
  if (difference < _hour) {
    return l10n.timeMinutesAgo(difference.inMinutes);
  }
  if (difference < _day) {
    return l10n.timeHoursAgo(difference.inHours);
  }
  if (difference < _week) {
    return l10n.timeDaysAgo(difference.inDays);
  }
  return MaterialLocalizations.of(context).formatShortDate(target);
}
