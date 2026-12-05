import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'thread_api.dart';
import 'thread_cache.dart';

/// The C-001 calls Screen 8 performs.
final threadApiProvider = Provider<ThreadApi>(
  (ref) => ThreadApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline state reads. Tests override this with an in-memory
/// store.
final threadJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final threadCacheProvider = Provider<ThreadCache>(
  (ref) => PreferencesThreadCache(ref.watch(threadJsonCacheStoreProvider)),
);

/// A single "now" for the expiry check; tests override it with a fixed clock.
final threadNowProvider = Provider<DateTime>((ref) => DateTime.now());
