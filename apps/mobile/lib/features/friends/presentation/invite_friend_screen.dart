import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:share_plus/share_plus.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/invite_controller.dart';
import '../data/friends_format.dart';
import '../data/friends_providers.dart';
import '../friends_routes.dart';
import 'widgets/invite_composer.dart';
import 'widgets/screen_lead.dart';

/// Screen 11: create and share a single-use invitation.
///
/// The invite link and its copy action own the screen
/// (`docs/Umbra/screens/11-invite-friend.md`); the email alternative and the
/// recent-invitation list stay quieter. The one-time plaintext token never
/// leaves this controller's state and is never persisted.
class InviteFriendScreen extends ConsumerStatefulWidget {
  const InviteFriendScreen({super.key});

  @override
  ConsumerState<InviteFriendScreen> createState() => _InviteFriendScreenState();
}

class _InviteFriendScreenState extends ConsumerState<InviteFriendScreen> {
  String? _noticeMessage;
  UmbraNoticeTone _noticeTone = UmbraNoticeTone.info;

  void _setNotice(
    String? message, {
    UmbraNoticeTone tone = UmbraNoticeTone.info,
  }) {
    if (!mounted) {
      return;
    }
    setState(() {
      _noticeMessage = message;
      _noticeTone = tone;
    });
  }

  void _back(BuildContext context) {
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    if (router.canPop()) {
      router.pop();
    } else {
      router.go(FriendsRoutes.friends);
    }
  }

  Future<void> _create() async {
    _setNotice(null);
    await ref.read(inviteControllerProvider.notifier).createLink();
    if (!mounted) {
      return;
    }
    setState(() => _noticeMessage = null);
  }

  Future<void> _copy(String link) async {
    try {
      await Clipboard.setData(ClipboardData(text: link));
      if (!mounted) {
        return;
      }
      _setNotice(
        AppLocalizations.of(context).inviteCopied,
        tone: UmbraNoticeTone.success,
      );
    } on Exception {
      if (!mounted) {
        return;
      }
      _setNotice(
        AppLocalizations.of(context).inviteCopyError,
        tone: UmbraNoticeTone.danger,
      );
    }
  }

  Future<void> _share(String link) async {
    final l10n = AppLocalizations.of(context);
    try {
      final result = await SharePlus.instance.share(
        ShareParams(text: link, subject: l10n.inviteShareSubject),
      );
      if (result.status == ShareResultStatus.unavailable) {
        _setNotice(l10n.inviteShareUnsupported, tone: UmbraNoticeTone.warning);
      }
    } on Exception {
      _setNotice(l10n.inviteShareUnsupported, tone: UmbraNoticeTone.warning);
    }
  }

  Future<void> _openShareSheet(String link) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;

    return UmbraSheet.show<void>(
      context,
      title: l10n.inviteShareSheetTitle,
      subtitle: l10n.inviteShareSheetBody,
      actions: [
        Builder(
          builder: (sheetContext) => UmbraButton(
            label: l10n.inviteShareClose,
            variant: UmbraButtonVariant.ghost,
            onPressed: () => Navigator.of(sheetContext).pop(),
          ),
        ),
        Builder(
          builder: (sheetContext) => UmbraButton(
            label: l10n.inviteShareSheetAction,
            onPressed: () {
              Navigator.of(sheetContext).pop();
              _share(link);
            },
          ),
        ),
      ],
      child: Center(
        child: Icon(
          Icons.ios_share_rounded,
          size: sizing.iconLg,
          color: colors.dusk700,
        ),
      ),
    );
  }

  Future<void> _sendEmail(String email) async {
    _setNotice(null);
    await ref.read(inviteControllerProvider.notifier).sendEmailInvite(email);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final state = ref.watch(inviteControllerProvider);
    final now = ref.watch(friendsNowProvider);
    final linkBase = ref.watch(inviteLinkBaseProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.inviteTitle,
        leading: IconButton(
          tooltip: l10n.inviteBack,
          icon: const BackButtonIcon(),
          onPressed: () => _back(context),
        ),
      ),
      body: _InviteBody(
        state: state,
        now: now,
        linkBase: linkBase,
        noticeMessage: _noticeMessage,
        noticeTone: _noticeTone,
        onCopy: _copy,
        onCreate: _create,
        onShare: _openShareSheet,
        onSendEmail: _sendEmail,
        onRetryAll: () => ref.invalidate(inviteControllerProvider),
        onRetryInvites: () =>
            ref.read(inviteControllerProvider.notifier).retryInvites(),
      ),
    );
  }
}

class _InviteBody extends StatelessWidget {
  const _InviteBody({
    required this.state,
    required this.now,
    required this.linkBase,
    required this.noticeMessage,
    required this.noticeTone,
    required this.onCopy,
    required this.onCreate,
    required this.onShare,
    required this.onSendEmail,
    required this.onRetryAll,
    required this.onRetryInvites,
  });

  final AsyncValue<InviteData> state;
  final DateTime now;
  final String linkBase;
  final String? noticeMessage;
  final UmbraNoticeTone noticeTone;
  final Future<void> Function(String link) onCopy;
  final Future<void> Function() onCreate;
  final Future<void> Function(String link) onShare;
  final Future<void> Function(String email) onSendEmail;
  final VoidCallback onRetryAll;
  final VoidCallback onRetryInvites;

  @override
  Widget build(BuildContext context) {
    final data = state.value;
    if (data == null) {
      if (state.hasError) {
        return _InviteError(onRetry: onRetryAll);
      }
      return _InviteLoading();
    }

    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final deviceClass = umbraDeviceClassForWidth(
      MediaQuery.sizeOf(context).width,
    );
    final wide =
        deviceClass == UmbraDeviceClass.tablet ||
        deviceClass == UmbraDeviceClass.desktop;

    final created = data.created;
    final link = created == null
        ? null
        : inviteLinkFor(linkBase, created.token);
    final expired =
        created != null && inviteIsExpired(created.invite.expiresAt, now);
    final failureMessage = data.createFailure == null
        ? null
        : inviteFailureMessage(l10n, data.createFailure!);

    final composer = InviteComposer(
      link: link,
      expiresAt: created?.invite.expiresAt,
      expired: expired,
      creating: data.creating,
      offline: data.offline,
      noticeMessage: noticeMessage ?? failureMessage,
      noticeTone: noticeMessage != null ? noticeTone : UmbraNoticeTone.danger,
      onCreate: () => onCreate(),
      onCopy: link == null || expired ? null : () => onCopy(link),
      onShare: link == null || expired ? null : () => onShare(link),
    );

    final email = EmailInviteForm(
      offline: data.offline,
      sending: data.sendingEmail,
      sentTo: data.sentTo,
      failureMessage: data.emailFailure == null
          ? null
          : inviteFailureMessage(l10n, data.emailFailure!),
      onSend: onSendEmail,
    );

    final recent = RecentInvites(
      invites: data.invites,
      error: data.invitesError,
      now: now,
      onRetry: onRetryInvites,
    );

    final notice = data.offline
        ? UmbraInlineNotice(
            message: l10n.inviteOfflineNotice,
            tone: UmbraNoticeTone.info,
            liveRegion: true,
          )
        : null;

    if (wide) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (notice != null)
            Padding(
              padding: EdgeInsets.fromLTRB(
                spacing.space6,
                spacing.space4,
                spacing.space6,
                0,
              ),
              child: notice,
            ),
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  flex: 3,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(
                      spacing.space6,
                      spacing.space4,
                      spacing.space5,
                      spacing.space6,
                    ),
                    children: [
                      ScreenLead(text: l10n.inviteSubtitle),
                      SizedBox(height: spacing.space5),
                      composer,
                    ],
                  ),
                ),
                Expanded(
                  flex: 2,
                  child: ListView(
                    padding: EdgeInsets.fromLTRB(
                      0,
                      spacing.space4,
                      spacing.space6,
                      spacing.space6,
                    ),
                    children: [
                      email,
                      SizedBox(height: spacing.space6),
                      recent,
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      );
    }

    return ListView(
      padding: EdgeInsets.fromLTRB(
        spacing.space5,
        spacing.space4,
        spacing.space5,
        spacing.space6,
      ),
      children: [
        if (notice != null) ...[notice, SizedBox(height: spacing.space4)],
        ScreenLead(text: l10n.inviteSubtitle),
        SizedBox(height: spacing.space4),
        composer,
        SizedBox(height: spacing.space6),
        email,
        SizedBox(height: spacing.space6),
        recent,
      ],
    );
  }
}

class _InviteLoading extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;

    return ListView(
      padding: EdgeInsets.all(spacing.space5),
      children: const [InviteSkeleton()],
    );
  }
}

class _InviteError extends StatelessWidget {
  const _InviteError({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Padding(
      padding: EdgeInsets.all(spacing.space5),
      child: UmbraErrorState(
        headline: l10n.inviteTitle,
        body: l10n.inviteLoadError,
        retryLabel: l10n.retryLabel,
        onRetry: onRetry,
      ),
    );
  }
}
