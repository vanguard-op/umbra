import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'memory_api.dart';
import 'memory_cache.dart';

/// The C-001 calls Screen 17 performs.
final memoryApiProvider = Provider<MemoryApi>(
  (ref) => MemoryApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline state reads. Tests override it with an in-memory
/// store.
final memoryJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final memoryCacheProvider = Provider<MemoryCache>(
  (ref) => PreferencesMemoryCache(ref.watch(memoryJsonCacheStoreProvider)),
);

/// The owner's locale and zone for the memory update timestamps.
final memoryLocaleProvider = Provider<String>((ref) {
  return ref.watch(sessionStateProvider).value?.user?.locale ?? 'en-US';
});

final memoryTimeZoneProvider = Provider<String>((ref) {
  return ref.watch(sessionStateProvider).value?.user?.timeZone ?? 'Etc/UTC';
});
