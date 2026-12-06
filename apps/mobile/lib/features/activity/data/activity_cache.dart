import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import '../../home/data/home_models.dart';

/// The cached action page Screen 15 shows while offline.
///
/// Only the unfiltered first page is stored; a filtered read never overwrites
/// it, so the Offline state can always show the owner's most recent activity
/// and apply the selected filters locally. A cache miss returns null and the
/// screen renders its declared empty state instead of a stale copy.
abstract class ActivityCache {
  Future<ActionPage?> readActions();

  Future<void> writeActions(ActionPage page);
}

class PreferencesActivityCache implements ActivityCache {
  const PreferencesActivityCache(this._store);

  static const _actionsKey = 'activity.actions.v1';

  final JsonCacheStore _store;

  @override
  Future<ActionPage?> readActions() async {
    final cached = await _store.read(_actionsKey);
    if (cached == null) {
      return null;
    }
    try {
      return ActionPage.fromJson(asObjectMap(cached.value));
    } catch (_) {
      // A contract-shaped snapshot is the only thing worth replaying.
      return null;
    }
  }

  @override
  Future<void> writeActions(ActionPage page) =>
      _store.write(_actionsKey, page.toJson());
}
