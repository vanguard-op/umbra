import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'connections_api.dart';
import 'connections_cache.dart';

/// Opens a provider consent page outside the app.
///
/// The seam lets a widget test observe the launched URL without the platform
/// plugin, and keeps the plugin call out of the screen's build path.
abstract class ExternalBrowserLauncher {
  Future<bool> open(String url);
}

class UrlLauncherBrowserLauncher implements ExternalBrowserLauncher {
  const UrlLauncherBrowserLauncher();

  @override
  Future<bool> open(String url) async {
    final uri = Uri.tryParse(url);
    if (uri == null || !uri.hasScheme) {
      return false;
    }
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }
}

final browserLauncherProvider = Provider<ExternalBrowserLauncher>(
  (ref) => const UrlLauncherBrowserLauncher(),
);

/// The C-001 calls Screen 14 performs.
final connectionsApiProvider = Provider<ConnectionsApi>(
  (ref) => ConnectionsApi(ref.watch(apiClientProvider)),
);

/// The cache the Offline state reads. Tests override it with an in-memory
/// store.
final connectionsJsonCacheStoreProvider = Provider<JsonCacheStore>(
  (ref) => SharedPreferencesJsonCacheStore(),
);

final connectionsCacheProvider = Provider<ConnectionsCache>(
  (ref) =>
      PreferencesConnectionsCache(ref.watch(connectionsJsonCacheStoreProvider)),
);
