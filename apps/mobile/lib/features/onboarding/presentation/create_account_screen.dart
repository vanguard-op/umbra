import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/create_account_controller.dart';
import '../controllers/onboarding_draft_controller.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 3: create an account with a passkey or a one-time email code
/// (FEAT-001, Flow 1).
///
/// The single Create account action owns the screen; the email field, the
/// one-time-code fallback, and the duplicate-email resume stay quieter around
/// it. When [signIn] is true the same screen resumes an existing account.
class CreateAccountScreen extends ConsumerStatefulWidget {
  const CreateAccountScreen({super.key, this.signIn = false});

  final bool signIn;

  @override
  ConsumerState<CreateAccountScreen> createState() =>
      _CreateAccountScreenState();
}

class _CreateAccountScreenState extends ConsumerState<CreateAccountScreen> {
  final _email = TextEditingController();
  final _code = TextEditingController();
  bool _emailTouched = false;
  bool _codeTouched = false;
  bool _navigated = false;

  AccountIntent get _initialIntent =>
      widget.signIn ? AccountIntent.signIn : AccountIntent.create;

  @override
  void initState() {
    super.initState();
    // A duplicate-email resume keeps the address the owner already typed.
    _email.text = ref.read(onboardingDraftProvider).email;
  }

  @override
  void dispose() {
    _email.dispose();
    _code.dispose();
    super.dispose();
  }

  bool get _emailValid {
    return RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(_email.text.trim());
  }

  void _onEmailChanged(String value) {
    setState(() => _emailTouched = true);
  }

  void _onCodeChanged(String value) {
    setState(() => _codeTouched = true);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final intent = _initialIntent;
    final provider = createAccountControllerProvider(intent);
    final state = ref.watch(provider);
    final online = ref.watch(isOnlineProvider) ?? true;
    final draft = ref.watch(onboardingDraftProvider);

    final creating = state.intent == AccountIntent.create;
    final passkeyPhase = state.phase == AccountPhase.passkey;
    final attestationMissing = creating && draft.attestationToken == null;
    final codeValid = _code.text.trim().isNotEmpty;
    final canSubmit =
        _emailValid &&
        online &&
        !state.busy &&
        !attestationMissing &&
        (passkeyPhase || !state.codeSent || codeValid);

    ref.listen<CreateAccountState>(provider, (previous, next) {
      if (next.completed && !_navigated) {
        _navigated = true;
        context.go(
          next.createdAccount ? AppRoute.profile.path : AppRoute.home.path,
        );
      }
    });

    final title = creating ? l10n.createTitle : l10n.signInTitle;
    final body = creating ? l10n.createBody : l10n.signInBody;
    final appBarTitle = creating ? l10n.signUpTitle : l10n.signInAction;

    final String submitLabel;
    if (passkeyPhase) {
      submitLabel = creating ? l10n.createAccountAction : l10n.signInAction;
    } else if (!state.codeSent) {
      submitLabel = l10n.sendEmailCodeAction;
    } else {
      submitLabel = l10n.verifyEmailCodeAction;
    }

    final String? loadingLabel;
    if (state.sendingCode) {
      loadingLabel = l10n.sendingCodeLabel;
    } else if (state.submitting) {
      loadingLabel = creating ? l10n.creatingAccountLabel : l10n.signingInLabel;
    } else {
      loadingLabel = null;
    }

    final emailError = _emailTouched && !_emailValid ? l10n.emailInvalid : null;
    final codeError = _codeTouched && !codeValid ? l10n.emailCodeInvalid : null;

    void submit() {
      ref
          .read(provider.notifier)
          .submit(email: _email.text.trim(), code: _code.text.trim());
    }

    return OnboardingLayout(
      appBar: UmbraAppBar(
        title: appBarTitle,
        leading: OnboardingBackButton(
          fallbackPath: creating ? AppRoute.age.path : AppRoute.welcome.path,
        ),
      ),
      footer: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // The age check gates this action, so its notice sits in the action
          // area rather than in the scrolling body. It can never be pushed
          // behind the submit button or clipped at a large text scale
          // (Screen 3, age-validation state).
          if (attestationMissing) ...[
            UmbraInlineNotice(
              message: l10n.attestationRequiredNotice,
              tone: UmbraNoticeTone.warning,
              icon: Icons.shield_outlined,
              actionLabel: l10n.attestationRequiredAction,
              onAction: () {
                ref
                    .read(onboardingDraftProvider.notifier)
                    .setEmail(_email.text.trim());
                context.go(AppRoute.age.path);
              },
              liveRegion: true,
            ),
            SizedBox(height: spacing.space3),
          ],
          UmbraButton(
            label: loadingLabel ?? submitLabel,
            expand: true,
            loading: state.busy,
            onPressed: canSubmit ? submit : null,
          ),
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: passkeyPhase
                ? l10n.useEmailCodeAction
                : l10n.usePasskeyAction,
            variant: UmbraButtonVariant.ghost,
            expand: true,
            onPressed: state.busy
                ? null
                : () {
                    if (passkeyPhase) {
                      ref.read(provider.notifier).useEmailCode();
                    } else {
                      ref.read(provider.notifier).usePasskey();
                    }
                  },
          ),
          if (state.phase == AccountPhase.emailCode && state.codeSent) ...[
            SizedBox(height: spacing.space1),
            Align(
              child: TextButton(
                onPressed: state.busy || state.resendSeconds > 0
                    ? null
                    : () {
                        ref
                            .read(provider.notifier)
                            .sendCode(_email.text.trim());
                      },
                child: Text(
                  state.resendSeconds > 0
                      ? l10n.resendEmailCodeIn(state.resendSeconds)
                      : l10n.resendEmailCodeAction,
                ),
              ),
            ),
          ],
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingStepHeader(title: title, body: body),
          SizedBox(height: spacing.space6),
          UmbraField(
            controller: _email,
            label: l10n.emailLabel,
            hint: l10n.emailHint,
            errorText: emailError,
            enabled: !state.busy,
            keyboardType: TextInputType.emailAddress,
            textInputAction: TextInputAction.next,
            autofocus: true,
            onChanged: _onEmailChanged,
          ),
          if (!passkeyPhase) ...[
            SizedBox(height: spacing.space4),
            if (state.codeSent)
              UmbraField(
                controller: _code,
                label: l10n.emailCodeLabel,
                hint: l10n.emailCodeHint,
                errorText: codeError,
                enabled: !state.busy,
                keyboardType: TextInputType.number,
                textInputAction: TextInputAction.done,
                onChanged: _onCodeChanged,
                onSubmitted: canSubmit ? (_) => submit() : null,
              )
            else
              Text(
                l10n.emailCodeHelper,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
          ],
          if (state.notice == AccountNotice.passkeyUnavailable) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.passkeyUnavailableNotice,
              tone: UmbraNoticeTone.warning,
              icon: Icons.key_off_outlined,
              liveRegion: true,
            ),
          ],
          if (state.duplicateEmail) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.duplicateEmailAlert,
              tone: UmbraNoticeTone.info,
              icon: Icons.person_outline,
              liveRegion: true,
            ),
          ],
          if (state.phase == AccountPhase.emailCode &&
              state.codeSent &&
              _emailValid) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.emailCodeSentNotice(_email.text.trim()),
              tone: UmbraNoticeTone.success,
              liveRegion: true,
            ),
          ],
          if (state.failure != null || state.error != null) ...[
            SizedBox(height: spacing.space4),
            UmbraInlineNotice(
              message: l10n.onboardingGenericError,
              tone: UmbraNoticeTone.danger,
              actionLabel: l10n.retryLabel,
              onAction: canSubmit ? submit : null,
              liveRegion: true,
            ),
          ],
        ],
      ),
    );
  }
}
