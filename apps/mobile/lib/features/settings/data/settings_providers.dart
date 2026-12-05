import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'settings_api.dart';
import 'settings_cache.dart';

/// The C-001 calls Screen 18 performs.
final settingsApiProvider = Provider<SettingsApi>(
  (ref) => SettingsApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline state reads. Tests override it with an in-memory
/// store.
final settingsJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final settingsCacheProvider = Provider<SettingsCache>(
  (ref) => PreferencesSettingsCache(ref.watch(settingsJsonCacheStoreProvider)),
);

/// The IANA identifiers the time-zone select offers (User.timeZone).
///
/// The owner's current zone is always present even when the bundled database
/// does not carry it, so an existing choice never disappears from the list.
final settingsTimeZonesProvider = Provider<List<String>>((ref) {
  final current =
      ref.watch(sessionStateProvider).value?.user?.timeZone ?? 'Etc/UTC';
  if (!tz.timeZoneDatabase.isInitialized) {
    tz_data.initializeTimeZones();
  }
  final zones = tz.timeZoneDatabase.locations.keys.toSet()..add('Etc/UTC');
  zones.add(current);
  final ordered = zones.toList()..sort();
  return ordered;
});
