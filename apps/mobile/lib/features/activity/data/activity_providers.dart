import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/session/session_providers.dart';
import '../../../core/storage/cache_store.dart';
import 'activity_api.dart';
import 'activity_cache.dart';
import 'activity_models.dart';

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

/// The Screen 15 status filter when the screen is composed without a router.
class ActivityStatusFilterController extends Notifier<ActionStatusFilter> {
  @override
  ActionStatusFilter build() => ActionStatusFilter.all;

  void select(ActionStatusFilter value) => state = value;
}

final activityStatusFilterProvider =
    NotifierProvider<ActivityStatusFilterController, ActionStatusFilter>(
      ActivityStatusFilterController.new,
    );

/// The Screen 15 date range when the screen is composed without a router.
///
/// The app carries all three filters in the location; these three providers
/// are only the fallback a widget test or a standalone preview reads, so the
/// same selection still drives the toolbar and the log.
class ActivityDateRangeFilterController extends Notifier<ActionDateRange> {
  @override
  ActionDateRange build() => const ActionDateRange.allTime();

  void select(ActionDateRange value) => state = value;
}

final activityDateRangeFilterProvider =
    NotifierProvider<ActivityDateRangeFilterController, ActionDateRange>(
      ActivityDateRangeFilterController.new,
    );

/// The Screen 15 category filter when the screen is composed without a
/// router.
class ActivityCategoryFilterController extends Notifier<ActionCategoryFilter> {
  @override
  ActionCategoryFilter build() => ActionCategoryFilter.all;

  void select(ActionCategoryFilter value) => state = value;
}

final activityCategoryFilterProvider =
    NotifierProvider<ActivityCategoryFilterController, ActionCategoryFilter>(
      ActivityCategoryFilterController.new,
    );

/// Opens the Stripe-hosted authentication step outside the app.
///
/// The seam lets a widget test observe the launched URL without the platform
/// plugin, and keeps the plugin call out of the screen's build path. Activity
/// owns its launcher rather than reaching into the Connections feature.
abstract class ActivityBrowserLauncher {
  Future<bool> open(String url);
}

class UrlLauncherActivityBrowserLauncher implements ActivityBrowserLauncher {
  const UrlLauncherActivityBrowserLauncher();

  @override
  Future<bool> open(String url) async {
    final uri = Uri.tryParse(url);
    if (uri == null || uri.scheme != 'https' || uri.host.isEmpty) {
      return false;
    }
    return launchUrl(uri, mode: LaunchMode.externalApplication);
  }
}

final activityBrowserLauncherProvider = Provider<ActivityBrowserLauncher>(
  (ref) => const UrlLauncherActivityBrowserLauncher(),
);
