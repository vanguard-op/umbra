import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import '../data/onboarding_providers.dart';
import '../data/passkey_authenticator.dart';
import 'onboarding_draft_controller.dart';

/// Whether the screen creates an account or resumes an existing one
/// (FEAT-001, Screen 3).
enum AccountIntent { create, signIn }

/// The two ways C-001 authenticates: a passkey or a one-time email code
/// (Screen 3 Code fallback).
enum AccountPhase { passkey, emailCode }

enum AccountNotice { none, passkeyUnavailable }

/// The Create Account screen's declared states (Screen 3, FEAT-001).
class CreateAccountState {
  const CreateAccountState({
    this.intent = AccountIntent.create,
    this.phase = AccountPhase.passkey,
    this.submitting = false,
    this.sendingCode = false,
    this.codeSent = false,
    this.resendSeconds = 0,
    this.failure,
    this.error,
    this.duplicateEmail = false,
    this.notice = AccountNotice.none,
    this.completed = false,
    this.createdAccount = false,
  });

  final AccountIntent intent;
  final AccountPhase phase;
  final bool submitting;
  final bool sendingCode;
  final bool codeSent;
  final int resendSeconds;
  final ApiFailure? failure;
  final Object? error;
  final bool duplicateEmail;
  final AccountNotice notice;
  final bool completed;
  final bool createdAccount;

  bool get busy => submitting || sendingCode;

  CreateAccountState copyWith({
    AccountIntent? intent,
    AccountPhase? phase,
    bool? submitting,
    bool? sendingCode,
    bool? codeSent,
    int? resendSeconds,
    ApiFailure? failure,
    Object? error,
    bool? duplicateEmail,
    AccountNotice? notice,
    bool? completed,
    bool? createdAccount,
    bool clearFailure = false,
    bool clearError = false,
  }) {
    return CreateAccountState(
      intent: intent ?? this.intent,
      phase: phase ?? this.phase,
      submitting: submitting ?? this.submitting,
      sendingCode: sendingCode ?? this.sendingCode,
      codeSent: codeSent ?? this.codeSent,
      resendSeconds: resendSeconds ?? this.resendSeconds,
      failure: clearFailure ? null : (failure ?? this.failure),
      error: clearError ? null : (error ?? this.error),
      duplicateEmail: duplicateEmail ?? this.duplicateEmail,
      notice: notice ?? this.notice,
      completed: completed ?? this.completed,
      createdAccount: createdAccount ?? this.createdAccount,
    );
  }
}

class CreateAccountController extends Notifier<CreateAccountState> {
  CreateAccountController(this.initialIntent);

  static const _resendSeconds = 30;
  static const _resendTick = Duration(seconds: 1);

  /// The route's starting intent; the state can still switch to sign-in when
  /// the address already has an account.
  final AccountIntent initialIntent;

  Timer? _resendTimer;

  @override
  CreateAccountState build() {
    ref.onDispose(_cancelResend);
    return CreateAccountState(intent: initialIntent);
  }

  void switchIntent(AccountIntent intent) {
    _cancelResend();
    state = CreateAccountState(intent: intent);
  }

  void useEmailCode() {
    state = state.copyWith(
      phase: AccountPhase.emailCode,
      clearFailure: true,
      clearError: true,
    );
  }

  void usePasskey() {
    _cancelResend();
    state = state.copyWith(
      phase: AccountPhase.passkey,
      codeSent: false,
      resendSeconds: 0,
      clearFailure: true,
      clearError: true,
    );
  }

  void clearTransient() {
    _cancelResend();
    state = state.copyWith(
      codeSent: false,
      resendSeconds: 0,
      duplicateEmail: false,
      notice: AccountNotice.none,
      clearFailure: true,
      clearError: true,
    );
  }

  Future<void> sendCode(String email) async {
    if (state.busy) {
      return;
    }
    state = state.copyWith(
      sendingCode: true,
      clearFailure: true,
      clearError: true,
    );
    try {
      await ref
          .read(onboardingApiProvider)
          .sendEmailCode(
            email: email,
            purpose: state.intent == AccountIntent.create
                ? 'registration'
                : 'sign_in',
          );
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        sendingCode: false,
        codeSent: true,
        resendSeconds: _resendSeconds,
      );
      _startResendCountdown();
    } on ApiException catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(sendingCode: false, failure: error.failure);
    } catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(sendingCode: false, error: error);
    }
  }

  Future<void> submit({required String email, required String code}) async {
    if (state.busy) {
      return;
    }
    ref.read(onboardingDraftProvider.notifier).setEmail(email);

    if (state.phase == AccountPhase.emailCode) {
      if (!state.codeSent) {
        await sendCode(email);
        return;
      }
      await _submitEmailCode(email: email, code: code);
      return;
    }

    await _submitPasskey(email: email);
  }

  Future<void> _submitPasskey({required String email}) async {
    final draft = ref.read(onboardingDraftProvider);
    if (state.intent == AccountIntent.create &&
        draft.attestationToken == null) {
      state = state.copyWith(duplicateEmail: false);
      return;
    }

    state = state.copyWith(
      submitting: true,
      clearFailure: true,
      clearError: true,
    );
    final api = ref.read(onboardingApiProvider);
    final passkeys = ref.read(onboardingPasskeyProvider);

    try {
      final challenge = state.intent == AccountIntent.create
          ? await api.registrationOptions(email)
          : await api.signInOptions(email);
      final credential = state.intent == AccountIntent.create
          ? await passkeys.createCredential(challenge.publicKey)
          : await passkeys.getAssertion(challenge.publicKey);
      final session = state.intent == AccountIntent.create
          ? await api.register(
              email: email,
              attestationToken: draft.attestationToken!,
              challengeId: challenge.challengeId,
              credential: credential,
            )
          : await api.createPasskeySession(
              challengeId: challenge.challengeId,
              credential: credential,
            );
      await _complete(session, created: state.intent == AccountIntent.create);
    } on PasskeyUnavailable {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(
        submitting: false,
        phase: AccountPhase.emailCode,
        notice: AccountNotice.passkeyUnavailable,
      );
      await sendCode(email);
    } on PasskeyCancelled {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(submitting: false);
    } on PasskeyFailure {
      if (!ref.mounted) {
        return;
      }
      // A platform authenticator can fail after the user finishes the sheet,
      // for example when the device credential service is unavailable. Offer
      // the one-time email code fallback instead of a misleading network error.
      state = state.copyWith(
        submitting: false,
        phase: AccountPhase.emailCode,
        notice: AccountNotice.passkeyUnavailable,
        clearFailure: true,
        clearError: true,
      );
      await sendCode(email);
    } on ApiException catch (error) {
      _handleApiFailure(error.failure);
    } catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(submitting: false, error: error);
    }
  }

  Future<void> _submitEmailCode({
    required String email,
    required String code,
  }) async {
    if (state.intent == AccountIntent.create &&
        ref.read(onboardingDraftProvider).attestationToken == null) {
      return;
    }
    state = state.copyWith(
      submitting: true,
      clearFailure: true,
      clearError: true,
    );
    try {
      final session = await ref
          .read(onboardingApiProvider)
          .createEmailCodeSession(
            email: email,
            code: code,
            attestationToken: state.intent == AccountIntent.create
                ? ref.read(onboardingDraftProvider).attestationToken
                : null,
          );
      await _complete(session, created: state.intent == AccountIntent.create);
    } on ApiException catch (error) {
      _handleApiFailure(error.failure);
    } catch (error) {
      if (!ref.mounted) {
        return;
      }
      state = state.copyWith(submitting: false, error: error);
    }
  }

  Future<void> _complete(Session session, {required bool created}) async {
    await ref.read(onboardingSessionProvider).signIn(session);
    if (created) {
      ref.read(onboardingDraftProvider.notifier).completeRegistration();
    }
    if (!ref.mounted) {
      return;
    }
    state = state.copyWith(
      submitting: false,
      sendingCode: false,
      completed: true,
      createdAccount: created,
    );
  }

  void _handleApiFailure(ApiFailure failure) {
    if (!ref.mounted) {
      return;
    }
    if (failure is ConflictFailure) {
      _cancelResend();
      state = state.copyWith(
        submitting: false,
        sendingCode: false,
        duplicateEmail: true,
        intent: AccountIntent.signIn,
        codeSent: false,
        resendSeconds: 0,
        clearFailure: true,
      );
      return;
    }
    state = state.copyWith(
      submitting: false,
      sendingCode: false,
      failure: failure,
    );
  }

  void _startResendCountdown() {
    _cancelResend();
    _resendTimer = Timer.periodic(_resendTick, (timer) {
      if (!ref.mounted) {
        timer.cancel();
        return;
      }
      final next = state.resendSeconds - 1;
      if (next <= 0) {
        timer.cancel();
        _resendTimer = null;
        state = state.copyWith(resendSeconds: 0);
      } else {
        state = state.copyWith(resendSeconds: next);
      }
    });
  }

  void _cancelResend() {
    _resendTimer?.cancel();
    _resendTimer = null;
  }
}

final createAccountControllerProvider = NotifierProvider.autoDispose
    .family<CreateAccountController, CreateAccountState, AccountIntent>(
      CreateAccountController.new,
    );
