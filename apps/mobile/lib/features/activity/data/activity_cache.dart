import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import 'activity_models.dart';

/// The cached action page Screen 15 shows while offline.
///
/// Only the unfiltered first page is stored; a filtered read never overwrites
/// it, so the Offline state can always show the owner's most recent activity
/// and apply the selected filters locally. The snapshot keeps the full C-001
/// entity, including its category parameters and durable versions, so the
/// edited marker survives a restart. A cache miss returns null and the screen
/// renders its declared empty state instead of a stale copy.
abstract class ActivityCache {
  Future<ActivityActionPage?> readActions();

  Future<void> writeActions(ActivityActionPage page);
}

class PreferencesActivityCache implements ActivityCache {
  const PreferencesActivityCache(this._store);

  static const _actionsKey = 'activity.actions.v2';

  final JsonCacheStore _store;

  @override
  Future<ActivityActionPage?> readActions() async {
    final cached = await _store.read(_actionsKey);
    if (cached == null) {
      return null;
    }
    try {
      return ActivityActionPage.fromJson(asObjectMap(cached.value));
    } catch (_) {
      // A contract-shaped snapshot is the only thing worth replaying.
      return null;
    }
  }

  @override
  Future<void> writeActions(ActivityActionPage page) =>
      _store.write(_actionsKey, page.toJson());
}
