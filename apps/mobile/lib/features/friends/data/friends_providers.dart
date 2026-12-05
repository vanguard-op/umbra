import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'friends_api.dart';
import 'friends_cache.dart';

/// The C-001 calls Screens 9-11 perform.
final friendsApiProvider = Provider<FriendsApi>(
  (ref) => FriendsApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline states read. Tests override it with an in-memory
/// store.
final friendsJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final friendsCacheProvider = Provider<FriendsCache>(
  (ref) => PreferencesFriendsCache(ref.watch(friendsJsonCacheStoreProvider)),
);

/// A single "now" for invitation expiry; tests override it with a fixed clock.
final friendsNowProvider = Provider<DateTime>((ref) => DateTime.now());

/// The public web route a shared invitation opens (Flow 2).
///
/// The mobile build cannot read the web host from its own environment, so the
/// public product domain is the default and a flavor may override it. It is
/// public configuration, never a secret.
final inviteLinkBaseProvider = Provider<String>(
  (ref) => 'https://umbra.app/invite',
);

/// Builds the single-use link from the token C-001 returns once.
String inviteLinkFor(String base, String token) {
  final normalized = base.endsWith('/')
      ? base.substring(0, base.length - 1)
      : base;
  return '$normalized/${Uri.encodeComponent(token)}';
}
