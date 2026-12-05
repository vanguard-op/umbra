import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/router/router_guard.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/create_account_controller.dart';
import '../controllers/onboarding_draft_controller.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 3: Create Account.
///
/// One email field and one primary action carry the step; the passkey is the
/// default and the one-time email code is the declared fallback (FEAT-001,
/// Flow 1 alternate path B).
class CreateAccountScreen extends ConsumerStatefulWidget {
  const CreateAccountScreen({super.key, required this.signIn});

  final bool signIn;

  @override
  ConsumerState<CreateAccountScreen> createState() =>
      _CreateAccountScreenState();
}

class _CreateAccountScreenState extends ConsumerState<CreateAccountScreen> {
  late final TextEditingController _email;
  late final TextEditingController _code;
  bool _showEmailError = false;
  bool _showCodeError = false;

  @override
  void initState() {
    super.initState();
    final draft = ref.read(onboardingDraftProvider);
    _email = TextEditingController(text: draft.email);
    _code = TextEditingController();
  }

  @override
  void dispose() {
    _email.dispose();
    _code.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final controllerProvider = createAccountControllerProvider(
      widget.signIn ? AccountIntent.signIn : AccountIntent.create,
    );
    final state = ref.watch(controllerProvider);
    final draft = ref.watch(onboardingDraftProvider);
    final online = ref.watch(isOnlineProvider) != false;
    final creating = state.intent == AccountIntent.create;
    final codeMode = state.phase == AccountPhase.emailCode;
    final email = _email.text.trim();
    final emailValid = _isEmail(email);
    final needsAttestation = creating && draft.attestationToken == null;
    final from = GoRouterState.of(context).uri.queryParameters['from'];
    final returnPath = safeReturnPath(from);
    final busy = state.busy;
    final codeReady =
        !codeMode || !state.codeSent || _code.text.trim().isNotEmpty;

    ref.listen(controllerProvider, (previous, next) {
      if (!next.completed) {
        return;
      }
      if (next.createdAccount) {
        context.go(AppRoute.profile.path);
      } else {
        context.go(returnPath ?? AppRoute.home.path);
      }
    });

    return OnboardingScaffold(
      title: creating ? l10n.signUpTitle : l10n.signInAction,
      onBack: () => context.go(
        creating
            ? _withFrom(AppRoute.age.path, returnPath)
            : AppRoute.welcome.path,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (!online) ...[
            const OnboardingOfflineNotice(),
            SizedBox(height: tokens.spacing.space5),
          ],
          OnboardingHeading(
            headline: creating ? l10n.createTitle : l10n.signInTitle,
            body: creating ? l10n.createBody : l10n.signInBody,
          ),
          SizedBox(height: tokens.spacing.space7),
          if (needsAttestation) ...[
            OnboardingNotice(
              message: l10n.attestationRequiredNotice,
              icon: Icons.verified_user_outlined,
            ),
            SizedBox(height: tokens.spacing.space3),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(
                onPressed: () =>
                    context.go(_withFrom(AppRoute.age.path, returnPath)),
                style: TextButton.styleFrom(
                  minimumSize: Size(0, tokens.sizing.buttonHeight),
                ),
                child: Text(l10n.attestationRequiredAction),
              ),
            ),
            SizedBox(height: tokens.spacing.space5),
          ],
          if (state.notice == AccountNotice.passkeyUnavailable) ...[
            OnboardingNotice(
              message: l10n.passkeyUnavailableNotice,
              icon: Icons.key_off_outlined,
            ),
            SizedBox(height: tokens.spacing.space5),
          ],
          if (state.duplicateEmail) ...[
            OnboardingError(message: l10n.duplicateEmailAlert),
            SizedBox(height: tokens.spacing.space5),
          ],
          if (state.failure != null) ...[
            OnboardingError(
              message: _errorMessage(l10n, state.failure),
              onRetry: !busy && emailValid
                  ? () => ref
                        .read(controllerProvider.notifier)
                        .submit(email: email, code: _code.text.trim())
                  : null,
            ),
            SizedBox(height: tokens.spacing.space5),
          ] else if (state.error != null) ...[
            OnboardingError(
              message: l10n.onboardingGenericError,
              onRetry: !busy && emailValid
                  ? () => ref
                        .read(controllerProvider.notifier)
                        .submit(email: email, code: _code.text.trim())
                  : null,
            ),
            SizedBox(height: tokens.spacing.space5),
          ],
          OnboardingCard(
            child: AutofillGroup(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  OnboardingField(
                    label: l10n.emailLabel,
                    error: _showEmailError && !emailValid
                        ? l10n.emailInvalid
                        : null,
                    child: TextField(
                      controller: _email,
                      enabled: !busy,
                      keyboardType: TextInputType.emailAddress,
                      textInputAction: TextInputAction.done,
                      autocorrect: false,
                      autofillHints: const [AutofillHints.email],
                      decoration: InputDecoration(hintText: l10n.emailHint),
                      onChanged: (value) {
                        setState(() {
                          _showEmailError = value.isNotEmpty;
                        });
                      },
                      onSubmitted: (_) => _submit(email, emailValid),
                    ),
                  ),
                  if (codeMode) ...[
                    SizedBox(height: tokens.spacing.space5),
                    if (state.codeSent)
                      OnboardingNotice(
                        message: l10n.emailCodeSentNotice(email),
                        icon: Icons.mark_email_read_outlined,
                      )
                    else
                      Text(
                        l10n.emailCodeHelper,
                        style: tokens.typography.caption.copyWith(
                          color: tokens.colors.textSecondary,
                        ),
                      ),
                    if (state.codeSent) ...[
                      SizedBox(height: tokens.spacing.space4),
                      OnboardingField(
                        label: l10n.emailCodeLabel,
                        error: _showCodeError && _code.text.trim().isEmpty
                            ? l10n.emailCodeInvalid
                            : null,
                        child: TextField(
                          controller: _code,
                          enabled: !busy,
                          keyboardType: TextInputType.number,
                          textInputAction: TextInputAction.done,
                          autofillHints: const [AutofillHints.oneTimeCode],
                          decoration: InputDecoration(
                            hintText: l10n.emailCodeHint,
                          ),
                          onChanged: (value) {
                            setState(() {
                              _showCodeError = value.isNotEmpty;
                            });
                          },
                          onSubmitted: (_) => _submit(email, emailValid),
                        ),
                      ),
                    ],
                  ],
                ],
              ),
            ),
          ),
          SizedBox(height: tokens.spacing.space5),
          OnboardingPrimaryButton(
            label: _primaryLabel(l10n, state),
            busy: busy,
            busyLabel: state.sendingCode
                ? l10n.sendingCodeLabel
                : creating
                ? l10n.creatingAccountLabel
                : l10n.signingInLabel,
            onPressed:
                !online || needsAttestation || busy || !emailValid || !codeReady
                ? null
                : () => _submit(email, emailValid),
          ),
          SizedBox(height: tokens.spacing.space2),
          if (codeMode && state.codeSent)
            TextButton(
              onPressed: !online || busy || state.resendSeconds > 0
                  ? null
                  : () => ref.read(controllerProvider.notifier).sendCode(email),
              style: TextButton.styleFrom(
                minimumSize: Size(0, tokens.sizing.buttonHeight),
              ),
              child: Text(
                state.resendSeconds > 0
                    ? l10n.resendEmailCodeIn(state.resendSeconds)
                    : l10n.resendEmailCodeAction,
              ),
            ),
          if (codeMode)
            TextButton(
              onPressed: busy
                  ? null
                  : () => ref.read(controllerProvider.notifier).usePasskey(),
              style: TextButton.styleFrom(
                minimumSize: Size(0, tokens.sizing.buttonHeight),
              ),
              child: Text(l10n.usePasskeyAction),
            )
          else
            TextButton(
              onPressed: busy
                  ? null
                  : () => ref.read(controllerProvider.notifier).useEmailCode(),
              style: TextButton.styleFrom(
                minimumSize: Size(0, tokens.sizing.buttonHeight),
              ),
              child: Text(l10n.useEmailCodeAction),
            ),
        ],
      ),
    );
  }

  void _submit(String email, bool emailValid) {
    if (email.isEmpty || !emailValid) {
      setState(() => _showEmailError = true);
      return;
    }
    final controllerProvider = createAccountControllerProvider(
      widget.signIn ? AccountIntent.signIn : AccountIntent.create,
    );
    final state = ref.read(controllerProvider);
    if (state.phase == AccountPhase.emailCode && state.codeSent) {
      if (_code.text.trim().isEmpty) {
        setState(() => _showCodeError = true);
        return;
      }
    }
    ref
        .read(controllerProvider.notifier)
        .submit(email: email, code: _code.text.trim());
  }

  String _primaryLabel(AppLocalizations l10n, CreateAccountState state) {
    if (state.phase == AccountPhase.emailCode) {
      return state.codeSent
          ? l10n.verifyEmailCodeAction
          : l10n.sendEmailCodeAction;
    }
    return state.intent == AccountIntent.create
        ? l10n.createAccountAction
        : l10n.signInAction;
  }

  String _errorMessage(AppLocalizations l10n, ApiFailure? failure) {
    return failure?.detail ?? l10n.onboardingGenericError;
  }

  String _withFrom(String path, String? from) {
    if (from == null) {
      return path;
    }
    return '$path?from=${Uri.encodeQueryComponent(from)}';
  }

  static bool _isEmail(String value) {
    if (value.length < 3 || value.contains(' ')) {
      return false;
    }
    final at = value.indexOf('@');
    if (at <= 0 || at == value.length - 1) {
      return false;
    }
    return value.substring(at + 1).contains('.');
  }
}
