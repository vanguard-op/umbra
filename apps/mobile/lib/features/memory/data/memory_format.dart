import 'package:intl/intl.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

import '../../../l10n/app_localizations.dart';
import 'memory_models.dart';

/// The memory kinds the add sheet offers, in the order Screen 17 lists them.
const memoryKinds = <String>['preference', 'boundary', 'relationship', 'fact'];

String memoryKindLabel(AppLocalizations l10n, String kind) {
  return switch (kind) {
    'preference' => l10n.memoryKindPreference,
    'boundary' => l10n.memoryKindBoundary,
    'relationship' => l10n.memoryKindRelationship,
    'fact' => l10n.memoryKindFact,
    _ => kind,
  };
}

/// The lifecycle badge a row shows; active and deleted carry no badge.
String? memoryStatusLabel(AppLocalizations l10n, String status) {
  return switch (status) {
    'proposed' => l10n.memoryStatusProposed,
    'corrected' => l10n.memoryStatusCorrected,
    _ => null,
  };
}

/// True when the memory still has a conversation to link to.
bool hasMemorySource(ShadowMemory memory) {
  final threadId = memory.sourceThreadId;
  return threadId != null && threadId.isNotEmpty;
}

/// Formats the last change in the owner's zone (Screen 17 row metadata).
String formatMemoryUpdated(DateTime updatedAt, String locale, String timeZone) {
  if (!tz.timeZoneDatabase.isInitialized) {
    tz_data.initializeTimeZones();
  }
  tz.Location location;
  try {
    location = tz.getLocation(timeZone);
  } catch (_) {
    location = tz.UTC;
  }
  final local = tz.TZDateTime.from(updatedAt.toUtc(), location);
  return DateFormat.yMMMd(locale).add_jm().format(local);
}
