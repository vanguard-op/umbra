import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'policy_api.dart';
import 'policy_cache.dart';

/// The C-001 calls Screens 12 and 13 perform.
final policyApiProvider = Provider<PolicyApi>(
  (ref) => PolicyApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline states read. Tests override it with an in-memory
/// store.
final policyJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final policyCacheProvider = Provider<PolicyCache>(
  (ref) => PreferencesPolicyCache(ref.watch(policyJsonCacheStoreProvider)),
);

/// The owner's locale for the spend amount and the editor's time-zone note.
final policyLocaleProvider = Provider<String>((ref) {
  return ref.watch(sessionStateProvider).value?.user?.locale ?? 'en-US';
});

/// The owner's zone for the quiet-hours note (FEAT-005, Screen 13).
final policyTimeZoneProvider = Provider<String>((ref) {
  return ref.watch(sessionStateProvider).value?.user?.timeZone ?? 'Etc/UTC';
});
