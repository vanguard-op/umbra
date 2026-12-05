import 'package:shared_preferences/shared_preferences.dart';

/// Creates the async preferences facade, or returns null when the platform
/// implementation is not registered (unit tests and unsupported hosts).
///
/// Stores fall back to an in-memory map so a widget test never needs a plugin
/// registration merely to build the app.
SharedPreferencesAsync? trySharedPreferences() {
  try {
    return SharedPreferencesAsync();
  } catch (_) {
    return null;
  }
}
