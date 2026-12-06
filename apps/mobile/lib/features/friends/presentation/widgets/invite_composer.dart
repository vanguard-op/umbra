import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/friends_format.dart';
import '../../data/friends_models.dart';

/// The invite link block that owns Screen 11.
///
/// The link and its copy action are the dominant element; the create,
/// regenerate, and share actions sit with it, while the email alternative and
/// recent invitations stay in their own quieter sections.
class InviteComposer extends StatelessWidget {
  const InviteComposer({
    super.key,
    required this.link,
    required this.expiresAt,
    required this.expired,
    required this.creating,
    required this.offline,
    required this.onCreate,
    this.onCopy,
    this.onShare,
    this.noticeMessage,
    this.noticeTone = UmbraNoticeTone.info,
  });

  final String? link;
  final DateTime? expiresAt;
  final bool expired;
  final bool creating;
  final bool offline;
  final VoidCallback onCreate;
  final VoidCallback? onCopy;
  final VoidCallback? onShare;
  final String? noticeMessage;
  final UmbraNoticeTone noticeTone;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final hasLink = link != null && link!.isNotEmpty;
    final canUseLink = hasLink && !expired;
    final helper = hasLink
        ? (expired ? l10n.inviteExpiredNotice : l10n.inviteLinkReady)
        : l10n.inviteLinkEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(title: l10n.inviteLinkHeading),
        SizedBox(height: spacing.space3),
        _InviteLinkField(link: link ?? '', expired: expired),
        SizedBox(height: spacing.space2),
        Text(
          helper,
          style: type.body.copyWith(
            color: expired ? colors.clay700 : colors.textSecondary,
          ),
        ),
        if (canUseLink && expiresAt != null) ...[
          SizedBox(height: spacing.space1),
          Text(
            l10n.inviteExpiresOn(formatFriendDate(context, expiresAt!)),
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ],
        if (noticeMessage != null) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: noticeMessage!,
            tone: noticeTone,
            liveRegion: true,
          ),
        ],
        SizedBox(height: spacing.space4),
        if (canUseLink)
          UmbraButton(
            label: l10n.inviteCopy,
            icon: Icons.copy_rounded,
            onPressed: onCopy,
            expand: true,
          )
        else if (hasLink)
          UmbraButton(
            label: l10n.inviteRegenerate,
            icon: Icons.refresh_rounded,
            onPressed: offline || creating ? null : onCreate,
            loading: creating,
            expand: true,
          )
        else
          UmbraButton(
            label: l10n.inviteCreate,
            icon: Icons.add_link_rounded,
            onPressed: offline || creating ? null : onCreate,
            loading: creating,
            expand: true,
          ),
        if (!canUseLink) ...[
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: l10n.inviteCopy,
            variant: UmbraButtonVariant.secondary,
            onPressed: null,
            expand: true,
          ),
        ],
        if (canUseLink) ...[
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: l10n.inviteShare,
            variant: UmbraButtonVariant.ghost,
            icon: Icons.ios_share_rounded,
            onPressed: onShare,
            expand: true,
          ),
        ],
        if (creating) ...[
          SizedBox(height: spacing.space2),
          Semantics(
            liveRegion: true,
            child: Text(
              l10n.inviteCreating,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
        ],
      ],
    );
  }
}

class _InviteLinkField extends StatefulWidget {
  const _InviteLinkField({required this.link, required this.expired});

  final String link;
  final bool expired;

  @override
  State<_InviteLinkField> createState() => _InviteLinkFieldState();
}

class _InviteLinkFieldState extends State<_InviteLinkField> {
  late final TextEditingController _controller;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.link);
  }

  @override
  void didUpdateWidget(covariant _InviteLinkField oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.link != widget.link) {
      _controller.text = widget.link;
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;

    return UmbraField(
      controller: _controller,
      label: l10n.inviteLinkLabel,
      hint: l10n.inviteLinkPlaceholder,
      readOnly: true,
      maxLines: 1,
      suffixIcon: Icon(
        widget.expired ? Icons.schedule_outlined : Icons.link_rounded,
        size: sizing.iconMd,
        color: colors.textSecondary,
      ),
    );
  }
}

/// The email alternative, deliberately quieter than the link block.
class EmailInviteForm extends StatefulWidget {
  const EmailInviteForm({
    super.key,
    required this.offline,
    required this.sending,
    required this.sentTo,
    required this.failureMessage,
    required this.onSend,
  });

  final bool offline;
  final bool sending;
  final String? sentTo;
  final String? failureMessage;
  final Future<void> Function(String email) onSend;

  @override
  State<EmailInviteForm> createState() => _EmailInviteFormState();
}

class _EmailInviteFormState extends State<EmailInviteForm> {
  late final TextEditingController _controller;
  String? _error;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController();
  }

  @override
  void didUpdateWidget(covariant EmailInviteForm oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.sentTo != null && widget.sentTo != oldWidget.sentTo) {
      _controller.clear();
      _error = null;
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final value = _controller.text;
    if (!isValidInviteEmail(value)) {
      setState(() => _error = l10n.inviteEmailInvalid);
      return;
    }
    setState(() => _error = null);
    await widget.onSend(value);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final enabled = !widget.offline && !widget.sending;
    final canSubmit = enabled && isValidInviteEmail(_controller.text);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(title: l10n.inviteEmailHeading),
        SizedBox(height: spacing.space3),
        UmbraField(
          controller: _controller,
          label: l10n.inviteEmailField,
          hint: l10n.inviteEmailPlaceholder,
          errorText: _error,
          keyboardType: TextInputType.emailAddress,
          textInputAction: TextInputAction.send,
          enabled: enabled,
          onChanged: (value) {
            setState(() {
              _error = value.isEmpty || isValidInviteEmail(value)
                  ? null
                  : l10n.inviteEmailInvalid;
            });
          },
          onSubmitted: (_) {
            if (canSubmit) {
              _submit();
            }
          },
        ),
        SizedBox(height: spacing.space3),
        UmbraButton(
          label: l10n.inviteEmailAction,
          variant: UmbraButtonVariant.secondary,
          onPressed: canSubmit ? _submit : null,
          loading: widget.sending,
          expand: true,
        ),
        if (widget.sentTo != null) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.inviteEmailSuccess(widget.sentTo!),
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
        if (widget.failureMessage != null) ...[
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: widget.failureMessage!,
            tone: UmbraNoticeTone.danger,
            liveRegion: true,
          ),
        ],
      ],
    );
  }
}

/// The recent-invitation list, the quietest section on Screen 11.
class RecentInvites extends StatelessWidget {
  const RecentInvites({
    super.key,
    required this.invites,
    required this.error,
    required this.now,
    required this.onRetry,
  });

  final List<InviteEntity> invites;
  final bool error;
  final DateTime now;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraSectionHeader(title: l10n.inviteRecentHeading),
        SizedBox(height: spacing.space3),
        if (error) ...[
          UmbraInlineNotice(
            message: l10n.inviteRecentError,
            tone: UmbraNoticeTone.danger,
            actionLabel: l10n.retryLabel,
            onAction: onRetry,
            liveRegion: true,
          ),
          SizedBox(height: spacing.space3),
        ],
        if (invites.isEmpty && !error)
          Text(
            l10n.inviteRecentEmpty,
            style: type.body.copyWith(color: colors.textSecondary),
          )
        else
          for (var index = 0; index < invites.length; index++) ...[
            if (index > 0) SizedBox(height: spacing.space1),
            _RecentInviteRow(invite: invites[index], now: now),
          ],
      ],
    );
  }
}

class _RecentInviteRow extends StatelessWidget {
  const _RecentInviteRow({required this.invite, required this.now});

  final InviteEntity invite;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final expired =
        invite.status == 'expired' || inviteIsExpired(invite.expiresAt, now);
    final status = expired && invite.status == 'pending'
        ? 'expired'
        : invite.status;
    final date = formatFriendDate(context, invite.expiresAt);
    final (tone, icon) = switch (status) {
      'resolved' => (UmbraBadgeTone.success, Icons.check_rounded),
      'expired' => (UmbraBadgeTone.warning, Icons.schedule_outlined),
      'revoked' => (UmbraBadgeTone.neutral, Icons.block_outlined),
      _ => (UmbraBadgeTone.info, Icons.hourglass_empty_rounded),
    };

    return UmbraListRow(
      title: invite.invitedEmail ?? l10n.inviteRecentFallback,
      subtitle: expired
          ? l10n.inviteExpiredOn(date)
          : l10n.inviteExpiresOn(date),
      trailing: UmbraBadge(
        label: inviteStatusLabel(l10n, status),
        tone: tone,
        icon: icon,
      ),
      showDivider: true,
    );
  }
}

/// The loading skeleton shaped like the link block, email form, and list.
class InviteSkeleton extends StatelessWidget {
  const InviteSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.inviteLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSkeleton(width: spacing.space8 * 2, height: spacing.space3),
            SizedBox(height: spacing.space3),
            UmbraSkeleton(height: sizing.inputHeight),
            SizedBox(height: spacing.space3),
            UmbraSkeleton(height: sizing.buttonHeight),
            SizedBox(height: spacing.space2),
            UmbraSkeleton(height: sizing.buttonHeight),
            SizedBox(height: spacing.space6),
            UmbraSkeleton(width: spacing.space8 * 2, height: spacing.space3),
            SizedBox(height: spacing.space3),
            UmbraSkeleton(height: sizing.inputHeight),
            SizedBox(height: spacing.space2),
            UmbraSkeleton(height: sizing.buttonHeight),
            SizedBox(height: spacing.space6),
            UmbraSkeleton(width: spacing.space8 * 2, height: spacing.space3),
            SizedBox(height: spacing.space3),
            for (var index = 0; index < 3; index++) ...[
              if (index > 0) SizedBox(height: spacing.space2),
              UmbraSkeleton(height: sizing.buttonHeight),
            ],
          ],
        ),
      ),
    );
  }
}
