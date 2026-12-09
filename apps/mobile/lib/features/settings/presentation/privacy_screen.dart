import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/privacy_controller.dart';
import '../data/privacy_providers.dart';
import '../settings_routes.dart';
import 'widgets/delete_account_dialog.dart';
import 'widgets/privacy_analytics_section.dart';

/// Screen 24: request a copy of the owner's data and delete the account with
/// its consequences stated (FEAT-015, Flow 8).
///
/// The deletion window and the consequence list in the confirmation own the
/// screen. The copy request and the destructive action sit beneath them; the
/// analytics choice keeps its device-local home after Settings' Privacy link
/// opens this screen.
class PrivacyScreen extends ConsumerStatefulWidget {
  const PrivacyScreen({super.key});

  @override
  ConsumerState<PrivacyScreen> createState() => _PrivacyScreenState();
}

class _PrivacyScreenState extends ConsumerState<PrivacyScreen> {
  /// The accepted request stays readable before the session ends and Welcome
  /// opens (Screen 24 Pending deletion).
  static const _pendingNoticeHold = Duration(seconds: 3);

  bool _copyHelpVisible = false;
  bool _copyContactFailed = false;
  bool _sessionExpired = false;
  bool _sessionEndScheduled = false;
  Timer? _sessionEndTimer;

  @override
  void dispose() {
    _sessionEndTimer?.cancel();
    super.dispose();
  }

  Future<void> _requestCopy() async {
    final l10n = AppLocalizations.of(context);
    setState(() {
      _copyHelpVisible = true;
      _copyContactFailed = false;
    });
    // EVT-033 records the owner's intent; it carries no address or identifier.
    ref.read(privacyControllerProvider.notifier).requestDataCopy();

    var opened = false;
    try {
      opened = await ref.read(privacyContactLauncherProvider)(
        Uri(scheme: 'mailto', path: l10n.supportEmail),
      );
    } catch (_) {
      opened = false;
    }
    if (!mounted) {
      return;
    }
    setState(() => _copyContactFailed = !opened);
  }

  Future<void> _deleteAccount() async {
    setState(() => _sessionExpired = false);
    final outcome = await DeleteAccountDialog.show(context);
    if (!mounted) {
      return;
    }
    if (outcome == DeleteAccountOutcome.sessionExpired) {
      setState(() => _sessionExpired = true);
    }
  }

  Future<void> _signIn() async {
    await ref.read(privacyControllerProvider.notifier).endSession();
  }

  void _scheduleSessionEnd() {
    if (_sessionEndScheduled) {
      return;
    }
    _sessionEndScheduled = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) {
        return;
      }
      _sessionEndTimer = Timer(_pendingNoticeHold, () {
        if (!mounted) {
          return;
        }
        ref.read(privacyControllerProvider.notifier).endSession();
      });
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(privacyControllerProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.privacyTitle,
        backTooltip: l10n.backLabel,
        // A pushed visit pops back to Settings; a direct link still offers the
        // declared Settings exit.
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const BackButtonIcon(),
          onPressed: () {
            if (context.canPop()) {
              context.pop();
            } else {
              context.go(SettingsRoutes.settings);
            }
          },
        ),
      ),
      body: async.when(
        loading: () => _PrivacyFrame(
          child: Semantics(
            container: true,
            liveRegion: true,
            label: l10n.privacyLoading,
            child: ExcludeSemantics(
              child: _PrivacyContent(
                loading: true,
                offline: false,
                failed: false,
                sessionExpired: false,
                copyHelpVisible: false,
                copyContactFailed: false,
                showAnalytics: false,
                onRequestCopy: _requestCopy,
                onDelete: _deleteAccount,
                onRetry: _retry,
                onSignIn: _signIn,
              ),
            ),
          ),
        ),
        error: (error, stack) => _PrivacyFrame(
          child: _PrivacyContent(
            loading: false,
            offline: false,
            failed: true,
            sessionExpired: false,
            copyHelpVisible: false,
            copyContactFailed: false,
            showAnalytics: false,
            onRequestCopy: _requestCopy,
            onDelete: _deleteAccount,
            onRetry: _retry,
            onSignIn: _signIn,
          ),
        ),
        data: (data) {
          if (data.pendingDeletion) {
            _scheduleSessionEnd();
            return _PendingDeletionNotice(l10n: l10n);
          }
          return _PrivacyFrame(
            child: _PrivacyContent(
              loading: false,
              offline: data.offline,
              failed: data.failed,
              sessionExpired: _sessionExpired,
              copyHelpVisible: _copyHelpVisible,
              copyContactFailed: _copyContactFailed,
              showAnalytics: true,
              onRequestCopy: _requestCopy,
              onDelete: _deleteAccount,
              onRetry: _retry,
              onSignIn: _signIn,
            ),
          );
        },
      ),
    );
  }

  void _retry() {
    ref.read(privacyControllerProvider.notifier).retry();
  }
}

class _PrivacyFrame extends StatelessWidget {
  const _PrivacyFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final wide =
        context.umbra.deviceClass == UmbraDeviceClass.tablet ||
        context.umbra.deviceClass == UmbraDeviceClass.desktop;

    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: wide ? spacing.space6 : spacing.space4,
        vertical: spacing.space5,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 10),
          child: child,
        ),
      ),
    );
  }
}

class _PrivacyContent extends StatelessWidget {
  const _PrivacyContent({
    required this.loading,
    required this.offline,
    required this.failed,
    required this.sessionExpired,
    required this.copyHelpVisible,
    required this.copyContactFailed,
    required this.showAnalytics,
    required this.onRequestCopy,
    required this.onDelete,
    required this.onRetry,
    required this.onSignIn,
  });

  final bool loading;
  final bool offline;
  final bool failed;
  final bool sessionExpired;
  final bool copyHelpVisible;
  final bool copyContactFailed;
  final bool showAnalytics;
  final VoidCallback onRequestCopy;
  final VoidCallback onDelete;
  final VoidCallback onRetry;
  final VoidCallback onSignIn;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final deleteEnabled = !loading && !offline && !failed && !sessionExpired;
    final copyEnabled = !loading;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const _DeletionWindow(),
        SizedBox(height: spacing.space6),
        _CopySection(
          enabled: copyEnabled,
          helpVisible: copyHelpVisible,
          contactFailed: copyContactFailed,
          onRequestCopy: onRequestCopy,
        ),
        SizedBox(height: spacing.space6),
        _DeleteSection(
          enabled: deleteEnabled,
          offline: offline,
          failed: failed,
          sessionExpired: sessionExpired,
          onDelete: onDelete,
          onRetry: onRetry,
          onSignIn: onSignIn,
        ),
        if (showAnalytics) ...[
          SizedBox(height: spacing.space6),
          const PrivacyAnalyticsSection(),
        ],
      ],
    );
  }
}

class _DeletionWindow extends StatelessWidget {
  const _DeletionWindow();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.schedule_outlined,
                size: sizing.iconSm,
                color: colors.textSecondary,
              ),
              SizedBox(width: spacing.space2),
              Text(
                l10n.privacyDeletionWindowLabel,
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
            ],
          ),
          SizedBox(height: spacing.space3),
          Text(
            l10n.privacyDeletionWindow,
            style: type.heading1.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space3),
          Text(
            l10n.privacyIntro,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}

class _CopySection extends StatelessWidget {
  const _CopySection({
    required this.enabled,
    required this.helpVisible,
    required this.contactFailed,
    required this.onRequestCopy,
  });

  final bool enabled;
  final bool helpVisible;
  final bool contactFailed;
  final VoidCallback onRequestCopy;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          l10n.privacyCopyHeading,
          style: type.heading2.copyWith(color: colors.textPrimary),
        ),
        SizedBox(height: spacing.space1),
        Text(
          l10n.privacyCopyBody,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: spacing.space3),
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: UmbraButton(
            label: l10n.privacyCopyAction,
            icon: Icons.mail_outline,
            onPressed: enabled ? onRequestCopy : null,
          ),
        ),
        if (helpVisible) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.privacyCopyHelp(l10n.supportEmail),
            tone: contactFailed
                ? UmbraNoticeTone.warning
                : UmbraNoticeTone.info,
            icon: Icons.privacy_tip_outlined,
            liveRegion: true,
          ),
        ],
      ],
    );
  }
}

class _DeleteSection extends StatelessWidget {
  const _DeleteSection({
    required this.enabled,
    required this.offline,
    required this.failed,
    required this.sessionExpired,
    required this.onDelete,
    required this.onRetry,
    required this.onSignIn,
  });

  final bool enabled;
  final bool offline;
  final bool failed;
  final bool sessionExpired;
  final VoidCallback onDelete;
  final VoidCallback onRetry;
  final VoidCallback onSignIn;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.privacyDeleteHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.privacyDeleteBody,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          if (offline) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.privacyDeleteOffline,
              tone: UmbraNoticeTone.warning,
              icon: Icons.cloud_off_outlined,
            ),
          ],
          if (failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.privacyLoadError,
              tone: UmbraNoticeTone.danger,
              actionLabel: l10n.retryLabel,
              onAction: onRetry,
              liveRegion: true,
            ),
          ],
          if (sessionExpired) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.privacySessionExpired,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.privacySignInAction,
              onAction: onSignIn,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          UmbraButton(
            label: l10n.privacyDeleteAction,
            variant: UmbraButtonVariant.destructive,
            icon: Icons.delete_outline,
            expand: true,
            onPressed: enabled ? onDelete : null,
          ),
        ],
      ),
    );
  }
}

class _PendingDeletionNotice extends StatelessWidget {
  const _PendingDeletionNotice({required this.l10n});

  final AppLocalizations l10n;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space4,
        vertical: spacing.space6,
      ),
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 8),
          child: Semantics(
            liveRegion: true,
            child: UmbraEmptyState(
              icon: Icons.check_circle_outline,
              headline: l10n.privacyPendingTitle,
              body: l10n.privacyPendingBody,
            ),
          ),
        ),
      ),
    );
  }
}
