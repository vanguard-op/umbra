import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'activity_api.dart';
import 'activity_cache.dart';

/// The C-001 calls Screens 15 and 16 perform.
final activityApiProvider = Provider<ActivityApi>(
  (ref) => ActivityApi(ref.watch(apiClientProvider)),
);

/// The cache the Screen 15 Offline state reads. Tests override it with an
/// in-memory store.
final activityJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final activityCacheProvider = Provider<ActivityCache>(
  (ref) => PreferencesActivityCache(ref.watch(activityJsonCacheStoreProvider)),
);

/// A single "now" so every relative time on a screen agrees; tests override it
/// with a fixed clock.
final activityNowProvider = Provider<DateTime>((ref) => DateTime.now());
