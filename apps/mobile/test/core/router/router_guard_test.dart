import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/router/router_guard.dart';
import 'package:umbra/core/session/session_state.dart';

import '../support/fakes.dart';

void main() {
  final attested = testUser();
  final pending = testUser(ageAttestedAt: null, status: 'pending');

  String? redirectFor(SessionState state, String location) {
    return appRedirect(session: AsyncData(state), location: location);
  }

  test('signed-out visitor is sent to Welcome and keeps the return path', () {
    expect(
      redirectFor(const SignedOut(), '/friends'),
      '/welcome?from=%2Ffriends',
    );
  });

  test('signed-out visitor may open the public entry routes', () {
    expect(redirectFor(const SignedOut(), '/welcome'), isNull);
    expect(redirectFor(const SignedOut(), '/age'), isNull);
    expect(redirectFor(const SignedOut(), '/sign-up'), isNull);
    expect(redirectFor(const SignedOut(), '/invite/token-1'), isNull);
  });

  test('unattested account is held at Age Attestation', () {
    expect(redirectFor(SignedIn(pending), '/home'), '/age');
    expect(redirectFor(SignedIn(pending), '/welcome'), '/age');
    expect(redirectFor(SignedIn(pending), '/age'), isNull);
  });

  test('attested owner at an auth entry route is sent to Home', () {
    expect(redirectFor(SignedIn(attested), '/welcome'), '/home');
    expect(redirectFor(SignedIn(attested), '/age'), '/home');
    expect(redirectFor(SignedIn(attested), '/'), '/home');
  });

  test('attested owner resumes an internal return path after sign-in', () {
    expect(
      redirectFor(SignedIn(attested), '/welcome?from=%2Ffriends'),
      '/friends',
    );
  });

  test('a crafted return path cannot leave the app', () {
    expect(safeReturnPath('https://evil.example'), isNull);
    expect(safeReturnPath('//evil.example/path'), isNull);
    expect(safeReturnPath('/welcome'), isNull);
    expect(safeReturnPath('/friends'), '/friends');
  });

  test('a signed-in owner stays on a protected route', () {
    expect(redirectFor(SignedIn(attested), '/threads/thread-1'), isNull);
  });

  test('loading holds the current location instead of flashing a gate', () {
    expect(
      appRedirect(session: const AsyncLoading(), location: '/friends'),
      isNull,
    );
  });
}
