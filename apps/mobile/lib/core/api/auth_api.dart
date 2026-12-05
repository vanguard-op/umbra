import '../api/api_client.dart';
import '../api/api_failure.dart';
import '../api/api_models.dart';

/// The C-001 account operations the mobile core performs directly.
///
/// Feature screens extend the surface with their own repositories; this class
/// covers session restore, the owner read, and sign-out (NFR-019).
class AuthApi {
  const AuthApi(this._client);

  final ApiClient _client;

  Future<User> currentUser() async {
    final user = User.fromJson(await _client.getJson('/v1/users/me'));
    return user;
  }

  Future<void> signOut() async {
    await _client.send(method: 'POST', path: '/v1/auth/sign-out');
  }

  /// Exposed so a controller can map an API failure without importing the client.
  static bool isUnauthorized(Object error) =>
      error is ApiException && error.failure is UnauthorizedFailure;
}
