import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'home_api.dart';
import 'home_cache.dart';

/// The C-001 reads Screens 6 and 7 perform (`GET /v1/threads`,
/// `GET /v1/approvals`).
final homeApiProvider = Provider<HomeApi>(
  (ref) => HomeApi(ref.watch(apiClientProvider)),
);

/// The JSON cache the offline states read from. Tests override it with an
/// in-memory store.
final jsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final homeCacheProvider = Provider<HomeCache>(
  (ref) => PreferencesHomeCache(ref.watch(jsonCacheStoreProvider)),
);

/// A single "now" so a screen's relative timestamps and the seven-day window
/// agree within one build; tests override it with a fixed clock.
final homeNowProvider = Provider<DateTime>((ref) => DateTime.now());
