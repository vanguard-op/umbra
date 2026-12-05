import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:share_plus/share_plus.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/invite_controller.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';
import '../friends_routes.dart';
import 'friends_layout.dart';

/// Screen 11: Invite Friend (FEAT-003, Flow 2).
///
/// The invite link and its copy action own the first view; email and the recent
/// invitation history stay beneath it. The plaintext token is kept in memory
/// only, so refreshing the screen never exposes a link the owner did not just
/// create.
class InviteFriendScreen extends ConsumerStatefulWidget {
  const InviteFriendScreen({super.key});

  @override
  ConsumerState<InviteFriendScreen> createState() => _InviteFriendScreenState();
}

class _InviteFriendScreenState extends ConsumerState<InviteFriendScreen> {
  final TextEditingController _email = TextEditingController();
  bool _copied = false;
  String? _copyError;
  String? _emailError;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final data = ref.watch(inviteControllerProvider);
    final horizontal = friendsHorizontalInset(context);

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        leading: IconButton(
          tooltip: l10n.inviteBack,
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.go(FriendsRoutes.friends),
        ),
        title: Text(l10n.inviteTitle),
      ),
      body: SafeArea(
        bottom: false,
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: friendsContentWidth(context)),
            child: data.when(
              skipLoadingOnRefresh: true,
              loading: () => _InviteSkeleton(horizontal: horizontal),
              error: (error, stack) => _InviteFailure(
                horizontal: horizontal,
                onRetry: () => ref.invalidate(inviteControllerProvider),
              ),
              data: (value) => _InviteContent(
                data: value,
                horizontal: horizontal,
                email: _email,
                copied: _copied,
                copyError: _copyError,
                emailError: _emailError,
                onCopy: _copyLink,
                onEmailChanged: () {
                  if (_emailError != null) {
                    setState(() => _emailError = null);
                  }
                },
                onSendEmail: _sendEmail,
              ),
            ),
          ),
        ),
      ),
    );
  }

  String? _linkFor(InviteData data) {
    final created = data.created;
    if (created == null) {
      return null;
    }
    return inviteLinkFor(ref.read(inviteLinkBaseProvider), created.token);
  }

  Future<void> _copyLink(InviteData data) async {
    final link = _linkFor(data);
    if (link == null) {
      return;
    }
    try {
      await Clipboard.setData(ClipboardData(text: link));
      if (!mounted) {
        return;
      }
      setState(() {
        _copied = true;
        _copyError = null;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }
      final l10n = AppLocalizations.of(context);
      setState(() {
        _copied = false;
        _copyError = l10n.inviteCopyError;
      });
    }
  }

  Future<void> _sendEmail(InviteData data) async {
    final candidate = _email.text.trim();
    if (!isValidInviteEmail(candidate)) {
      setState(
        () => _emailError = AppLocalizations.of(context).inviteEmailInvalid,
      );
      return;
    }
    setState(() => _emailError = null);
    final failure = await ref
        .read(inviteControllerProvider.notifier)
        .sendEmailInvite(candidate);
    if (!mounted) {
      return;
    }
    if (failure == null) {
      _email.clear();
    } else if (failure == FriendActionFailure.invalid) {
      setState(
        () => _emailError = AppLocalizations.of(context).inviteEmailInvalid,
      );
    }
  }
}

class _InviteContent extends ConsumerWidget {
  const _InviteContent({
    required this.data,
    required this.horizontal,
    required this.email,
    required this.copied,
    required this.copyError,
    required this.emailError,
    required this.onCopy,
    required this.onEmailChanged,
    required this.onSendEmail,
  });

  final InviteData data;
  final double horizontal;
  final TextEditingController email;
  final bool copied;
  final String? copyError;
  final String? emailError;
  final ValueChanged<InviteData> onCopy;
  final VoidCallback onEmailChanged;
  final ValueChanged<InviteData> onSendEmail;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final now = ref.watch(friendsNowProvider);
    final created = data.created;
    final link = created == null
        ? null
        : inviteLinkFor(ref.watch(inviteLinkBaseProvider), created.token);
    final expired =
        created != null && inviteIsExpired(created.invite.expiresAt, now);

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        Text(
          l10n.inviteSubtitle,
          style: tokens.typography.body.copyWith(color: colors.textSecondary),
        ),
        if (data.offline) ...[
          SizedBox(height: space.space4),
          UmbraOfflineNotice(message: l10n.inviteOfflineNotice),
        ],
        SizedBox(height: space.space5),
        _InviteLinkCard(
          data: data,
          link: link,
          expired: expired,
          copied: copied,
          copyError: copyError,
          onCopy: () => onCopy(data),
        ),
        SizedBox(height: space.space5),
        _EmailInviteCard(
          data: data,
          email: email,
          emailError: emailError,
          onChanged: onEmailChanged,
          onSend: () => onSendEmail(data),
        ),
        SizedBox(height: space.space6),
        _RecentInvites(data: data),
      ],
    );
  }
}

class _InviteLinkCard extends ConsumerWidget {
  const _InviteLinkCard({
    required this.data,
    required this.link,
    required this.expired,
    required this.copied,
    required this.copyError,
    required this.onCopy,
  });

  final InviteData data;
  final String? link;
  final bool expired;
  final bool copied;
  final String? copyError;
  final VoidCallback onCopy;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
        boxShadow: [...tokens.shadows.shadow1],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.inviteLinkHeading,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            link == null ? l10n.inviteLinkEmpty : l10n.inviteLinkReady,
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
          SizedBox(height: space.space4),
          if (data.creating)
            Semantics(
              label: l10n.inviteCreating,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  UmbraSkeletonBox(height: tokens.sizing.inputHeight),
                  SizedBox(height: space.space3),
                  Row(
                    children: [
                      UmbraSkeletonBox(
                        height: tokens.sizing.buttonHeight,
                        width: space.space8 * 2,
                      ),
                      SizedBox(width: space.space2),
                      UmbraSkeletonBox(
                        height: tokens.sizing.buttonHeight,
                        width: space.space8,
                      ),
                    ],
                  ),
                ],
              ),
            )
          else ...[
            InputDecorator(
              decoration: InputDecoration(
                labelText: l10n.inviteLinkLabel,
                hintText: link == null ? l10n.inviteLinkPlaceholder : null,
              ),
              child: SelectableText(
                link ?? '',
                style: tokens.typography.body.copyWith(
                  color: link == null
                      ? colors.textSecondary
                      : colors.textPrimary,
                ),
              ),
            ),
            if (expired) ...[
              SizedBox(height: space.space2),
              Text(
                l10n.inviteExpiredNotice,
                style: tokens.typography.caption.copyWith(
                  color: colors.clay700,
                ),
              ),
            ],
            SizedBox(height: space.space3),
            Wrap(
              spacing: space.space2,
              runSpacing: space.space2,
              children: [
                FilledButton(
                  onPressed: link == null || expired ? null : onCopy,
                  child: Text(l10n.inviteCopy),
                ),
                if (link != null && !expired)
                  OutlinedButton(
                    onPressed: () => showInviteShareSheet(context, link!),
                    child: Text(l10n.inviteShare),
                  ),
                if (link == null || expired)
                  FilledButton(
                    onPressed: data.offline || data.creating
                        ? null
                        : () => ref
                              .read(inviteControllerProvider.notifier)
                              .createLink(),
                    child: Text(
                      link == null ? l10n.inviteCreate : l10n.inviteRegenerate,
                    ),
                  ),
              ],
            ),
            if (copied) ...[
              SizedBox(height: space.space2),
              Text(
                l10n.inviteCopied,
                style: tokens.typography.caption.copyWith(
                  color: colors.sage700,
                ),
              ),
            ],
            if (copyError != null) ...[
              SizedBox(height: space.space2),
              Text(
                copyError!,
                style: tokens.typography.caption.copyWith(
                  color: colors.crimson700,
                ),
              ),
            ],
          ],
          if (data.createFailure != null) ...[
            SizedBox(height: space.space3),
            UmbraInlineError(
              message: inviteFailureMessage(l10n, data.createFailure!),
              retryLabel: l10n.retryLabel,
              onRetry: data.offline
                  ? () {}
                  : () => ref
                        .read(inviteControllerProvider.notifier)
                        .createLink(),
            ),
          ],
        ],
      ),
    );
  }
}

class _EmailInviteCard extends StatelessWidget {
  const _EmailInviteCard({
    required this.data,
    required this.email,
    required this.emailError,
    required this.onChanged,
    required this.onSend,
  });

  final InviteData data;
  final TextEditingController email;
  final String? emailError;
  final VoidCallback onChanged;
  final VoidCallback onSend;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;
    final disabled = data.offline || data.sendingEmail;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        border: Border.all(color: colors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.inviteEmailHeading,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space3),
          TextField(
            controller: email,
            enabled: !disabled,
            keyboardType: TextInputType.emailAddress,
            autofillHints: const [AutofillHints.email],
            textInputAction: TextInputAction.done,
            onChanged: (_) => onChanged(),
            onSubmitted: (_) {
              if (!disabled) {
                onSend();
              }
            },
            decoration: InputDecoration(
              labelText: l10n.inviteEmailField,
              hintText: l10n.inviteEmailPlaceholder,
              errorText: emailError,
            ),
          ),
          SizedBox(height: space.space3),
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton(
              onPressed: disabled ? null : onSend,
              child: data.sendingEmail
                  ? SizedBox(
                      width: tokens.sizing.iconMd,
                      height: tokens.sizing.iconMd,
                      child: const CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(l10n.inviteEmailAction),
            ),
          ),
          if (data.sentTo != null) ...[
            SizedBox(height: space.space2),
            Text(
              l10n.inviteEmailSuccess(data.sentTo!),
              style: tokens.typography.caption.copyWith(color: colors.sage700),
            ),
          ],
          if (data.emailFailure != null) ...[
            SizedBox(height: space.space3),
            UmbraInlineError(
              message: inviteFailureMessage(l10n, data.emailFailure!),
              retryLabel: l10n.retryLabel,
              onRetry: data.offline ? () {} : onSend,
            ),
          ],
        ],
      ),
    );
  }
}

class _RecentInvites extends ConsumerWidget {
  const _RecentInvites({required this.data});

  final InviteData data;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.inviteRecentHeading,
            style: tokens.typography.heading2.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space3),
        if (data.invitesError)
          UmbraInlineError(
            message: l10n.inviteRecentError,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(inviteControllerProvider.notifier).retryInvites(),
          ),
        if (data.invites.isEmpty && !data.invitesError)
          Text(
            l10n.inviteRecentEmpty,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          )
        else
          for (final invite in data.invites) ...[
            _RecentInviteRow(invite: invite),
            SizedBox(height: space.space2),
          ],
      ],
    );
  }
}

class _RecentInviteRow extends StatelessWidget {
  const _RecentInviteRow({required this.invite});

  final InviteEntity invite;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final tone = switch (invite.status) {
      'resolved' => UmbraBadgeTone.success,
      'expired' => UmbraBadgeTone.warning,
      'revoked' => UmbraBadgeTone.neutral,
      _ => UmbraBadgeTone.accent,
    };
    final date = formatFriendDate(context, invite.expiresAt);

    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: space.space4,
        vertical: space.space3,
      ),
      decoration: BoxDecoration(
        color: colors.surface,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        border: Border.all(color: colors.border),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  invite.invitedEmail ?? l10n.inviteRecentFallback,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: tokens.typography.label.copyWith(
                    color: colors.textPrimary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (invite.status == 'pending') ...[
                  SizedBox(height: space.space1),
                  Text(
                    l10n.inviteExpiresOn(date),
                    style: tokens.typography.caption.copyWith(
                      color: colors.textSecondary,
                    ),
                  ),
                ] else if (invite.status == 'expired') ...[
                  SizedBox(height: space.space1),
                  Text(
                    l10n.inviteExpiredOn(date),
                    style: tokens.typography.caption.copyWith(
                      color: colors.textSecondary,
                    ),
                  ),
                ],
              ],
            ),
          ),
          SizedBox(width: space.space3),
          UmbraStatusBadge(
            label: inviteStatusLabel(l10n, invite.status),
            tone: tone,
          ),
        ],
      ),
    );
  }
}

/// The declared Share sheet for the created link.
///
/// It calls the platform share sheet and keeps copy as the fallback, so a
/// device with no share target still lets the owner pass the link on.
Future<void> showInviteShareSheet(BuildContext context, String link) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    builder: (context) => _InviteShareSheet(link: link),
  );
}

class _InviteShareSheet extends StatefulWidget {
  const _InviteShareSheet({required this.link});

  final String link;

  @override
  State<_InviteShareSheet> createState() => _InviteShareSheetState();
}

class _InviteShareSheetState extends State<_InviteShareSheet> {
  bool _unavailable = false;
  bool _copied = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: space.space8 * 10),
        child: SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(
            space.space5,
            space.space2,
            space.space5,
            space.space5,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Semantics(
                header: true,
                child: Text(
                  l10n.inviteShareSheetTitle,
                  style: tokens.typography.heading1.copyWith(
                    color: colors.textPrimary,
                  ),
                ),
              ),
              SizedBox(height: space.space2),
              Text(
                l10n.inviteShareSheetBody,
                style: tokens.typography.body.copyWith(
                  color: colors.textSecondary,
                ),
              ),
              if (_unavailable) ...[
                SizedBox(height: space.space3),
                Text(
                  l10n.inviteShareUnsupported,
                  style: tokens.typography.caption.copyWith(
                    color: colors.amber900,
                  ),
                ),
              ],
              SizedBox(height: space.space5),
              FilledButton(
                onPressed: _share,
                child: Text(l10n.inviteShareSheetAction),
              ),
              SizedBox(height: space.space2),
              OutlinedButton(onPressed: _copy, child: Text(l10n.inviteCopy)),
              if (_copied) ...[
                SizedBox(height: space.space2),
                Text(
                  l10n.inviteCopied,
                  style: tokens.typography.caption.copyWith(
                    color: colors.sage700,
                  ),
                ),
              ],
              SizedBox(height: space.space4),
              TextButton(
                onPressed: () => Navigator.of(context).pop(),
                child: Text(l10n.inviteShareClose),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _share() async {
    final l10n = AppLocalizations.of(context);
    try {
      final result = await SharePlus.instance.share(
        ShareParams(text: widget.link, subject: l10n.inviteShareSubject),
      );
      if (!mounted) {
        return;
      }
      if (result.status == ShareResultStatus.unavailable) {
        setState(() => _unavailable = true);
      }
    } catch (_) {
      if (mounted) {
        setState(() => _unavailable = true);
      }
    }
  }

  Future<void> _copy() async {
    try {
      await Clipboard.setData(ClipboardData(text: widget.link));
      if (mounted) {
        setState(() => _copied = true);
      }
    } catch (_) {
      if (mounted) {
        final l10n = AppLocalizations.of(context);
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(l10n.inviteCopyError)));
      }
    }
  }
}

class _InviteSkeleton extends StatelessWidget {
  const _InviteSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;

    return Semantics(
      label: l10n.inviteLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space4, width: space.space8 * 4),
          SizedBox(height: space.space5),
          UmbraSkeletonBox(height: space.space8 * 3),
          SizedBox(height: space.space5),
          UmbraSkeletonBox(height: space.space8 * 2),
        ],
      ),
    );
  }
}

class _InviteFailure extends StatelessWidget {
  const _InviteFailure({required this.horizontal, required this.onRetry});

  final double horizontal;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.inviteLoadError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
