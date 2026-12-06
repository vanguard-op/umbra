import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/onboarding/controllers/create_account_controller.dart';
import 'package:umbra/features/onboarding/controllers/onboarding_draft_controller.dart';
import 'package:umbra/features/onboarding/data/onboarding_providers.dart';
import 'package:umbra/features/onboarding/data/passkey_authenticator.dart';

import 'support/onboarding_fakes.dart';

void main() {
  late FakeOnboardingApi api;
  late FakePasskeyAuthenticator passkeys;
  late FakeOnboardingSession session;
  late ProviderContainer container;

  setUp(() {
    api = FakeOnboardingApi();
    passkeys = FakePasskeyAuthenticator();
    session = FakeOnboardingSession();
    container = ProviderContainer(
      overrides: [
        onboardingApiProvider.overrideWithValue(api),
        onboardingPasskeyProvider.overrideWithValue(passkeys),
        onboardingSessionProvider.overrideWithValue(session),
      ],
    );
    addTearDown(container.dispose);
    final subscription = container.listen(
      createAccountControllerProvider(AccountIntent.create),
      (_, _) {},
    );
    addTearDown(subscription.close);
  });

  test(
    'creates the account, signs in, and consumes the attestation token',
    () async {
      container
          .read(onboardingDraftProvider.notifier)
          .setAttestationToken('attestation-1');

      await container
          .read(createAccountControllerProvider(AccountIntent.create).notifier)
          .submit(email: 'ama@example.com', code: '');

      final state = container.read(
        createAccountControllerProvider(AccountIntent.create),
      );
      expect(state.completed, isTrue);
      expect(state.createdAccount, isTrue);
      expect(api.registerCalls, 1);
      expect(api.lastAttestationToken, 'attestation-1');
      expect(passkeys.createCalls, 1);
      expect(session.signedIn, hasLength(1));
      expect(container.read(onboardingDraftProvider).attestationToken, isNull);
    },
  );

  test('a duplicate email switches the screen to sign-in', () async {
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    api.registerError = const ApiException(
      ConflictFailure(detail: 'The email exists.'),
    );

    await container
        .read(createAccountControllerProvider(AccountIntent.create).notifier)
        .submit(email: 'ama@example.com', code: '');

    final state = container.read(
      createAccountControllerProvider(AccountIntent.create),
    );
    expect(state.duplicateEmail, isTrue);
    expect(state.intent, AccountIntent.signIn);
    expect(state.completed, isFalse);
  });

  test(
    'an unavailable passkey switches to the email code and sends one',
    () async {
      container
          .read(onboardingDraftProvider.notifier)
          .setAttestationToken('attestation-1');
      passkeys.unavailable = true;

      await container
          .read(createAccountControllerProvider(AccountIntent.create).notifier)
          .submit(email: 'ama@example.com', code: '');

      final state = container.read(
        createAccountControllerProvider(AccountIntent.create),
      );
      expect(state.phase, AccountPhase.emailCode);
      expect(state.notice, AccountNotice.passkeyUnavailable);
      expect(state.codeSent, isTrue);
      expect(api.sendCodeCalls, 1);
      expect(api.lastCodePurpose, 'registration');
    },
  );

  test(
    'a platform passkey failure falls back to the email code instead of a generic error',
    () async {
      container
          .read(onboardingDraftProvider.notifier)
          .setAttestationToken('attestation-1');
      passkeys.failure = PasskeyFailure(Exception('platform failure'));

      await container
          .read(createAccountControllerProvider(AccountIntent.create).notifier)
          .submit(email: 'ama@example.com', code: '');

      final state = container.read(
        createAccountControllerProvider(AccountIntent.create),
      );
      expect(state.phase, AccountPhase.emailCode);
      expect(state.notice, AccountNotice.passkeyUnavailable);
      expect(state.codeSent, isTrue);
      expect(state.error, isNull);
      expect(state.failure, isNull);
      expect(api.sendCodeCalls, 1);
    },
  );

  test('a cancelled passkey returns to idle without an error', () async {
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    passkeys.cancelled = true;

    await container
        .read(createAccountControllerProvider(AccountIntent.create).notifier)
        .submit(email: 'ama@example.com', code: '');

    final state = container.read(
      createAccountControllerProvider(AccountIntent.create),
    );
    expect(state.completed, isFalse);
    expect(state.failure, isNull);
    expect(state.error, isNull);
    expect(state.submitting, isFalse);
  });

  test('sign-in exchanges an assertion for a session', () async {
    final provider = createAccountControllerProvider(AccountIntent.create);
    final controller = container.read(provider.notifier);
    controller.switchIntent(AccountIntent.signIn);

    await controller.submit(email: 'ama@example.com', code: '');

    expect(api.signInOptionsCalls, 1);
    expect(api.passkeySessionCalls, 1);
    expect(passkeys.assertionCalls, 1);
    expect(session.signedIn, hasLength(1));
    expect(
      container
          .read(createAccountControllerProvider(AccountIntent.create))
          .completed,
      isTrue,
    );
    expect(
      container
          .read(createAccountControllerProvider(AccountIntent.create))
          .createdAccount,
      isFalse,
    );
  });

  test('registration without an attestation token makes no request', () async {
    await container
        .read(createAccountControllerProvider(AccountIntent.create).notifier)
        .submit(email: 'ama@example.com', code: '');

    expect(api.registrationOptionsCalls, 0);
    expect(api.registerCalls, 0);
    expect(
      container
          .read(createAccountControllerProvider(AccountIntent.create))
          .completed,
      isFalse,
    );
  });
}
