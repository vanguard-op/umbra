import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/friend_group_format.dart';
import '../../data/friends_format.dart';
import '../../data/friends_models.dart';
import '../../../settings/data/voice_format.dart';

/// The consent state that anchors one friend row (Screen 9, FEAT-003).
///
/// The badge carries an icon and a label so colour never carries the meaning
/// alone (`branding.md` Accessibility), and it is deliberately larger than the
/// quiet name and avatar around it.
class FriendConsentBadge extends StatelessWidget {
  const FriendConsentBadge({super.key, required this.consent});

  final String consent;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final (background, foreground, icon) = switch (consent) {
      'none' => (colors.ink200, colors.ink700, Icons.block_outlined),
      'persistent' => (
        colors.sage100,
        colors.sage700,
        Icons.all_inclusive_rounded,
      ),
      _ => (colors.dusk100, colors.dusk700, Icons.looks_one_outlined),
    };

    return DecoratedBox(
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space3,
          vertical: spacing.space2,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: sizing.iconSm, color: foreground),
            SizedBox(width: spacing.space1),
            Flexible(
              child: Text(
                consentBadgeLabel(l10n, consent),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.bodyLg.copyWith(color: foreground),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The quiet badge naming a friend's voice override (Screen 9, FEAT-013).
///
/// It sits under the consent badge so the consent state keeps the row's focus,
/// and it names the preset in words rather than relying on the tint alone.
class FriendVoiceBadge extends StatelessWidget {
  const FriendVoiceBadge({super.key, required this.tone});

  final String tone;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
        border: Border.all(color: colors.border),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space2,
          vertical: spacing.space1,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.record_voice_over_outlined,
              size: sizing.iconSm,
              color: colors.textSecondary,
            ),
            SizedBox(width: spacing.space1),
            Flexible(
              child: Text(
                l10n.friendsVoiceBadge(voiceToneLabel(l10n, tone)),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The blocked badge that replaces consent on a friend the viewer blocked
/// (Screen 9, FEAT-010). It ellipsizes like the consent badge so a narrow
/// mobile row never overflows beside Unblock.
class FriendBlockedBadge extends StatelessWidget {
  const FriendBlockedBadge({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.crimson100,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space3,
          vertical: spacing.space2,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.block_outlined,
              size: sizing.iconSm,
              color: colors.crimson700,
            ),
            SizedBox(width: spacing.space1),
            Flexible(
              child: Text(
                l10n.friendsBlockedBadge,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.bodyLg.copyWith(color: colors.crimson700),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The quiet initials mark beside a friend or a request.
///
/// The current C-001 UserSummary omits another person's photo, so a local
/// initials mark is the only avatar the client can draw.
class InitialsAvatar extends StatelessWidget {
  const InitialsAvatar({super.key, required this.name, this.dimension});

  final String name;
  final double? dimension;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final size = dimension ?? sizing.buttonHeight;

    return ExcludeSemantics(
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: colors.surfaceSecondary,
          shape: BoxShape.circle,
        ),
        child: Text(
          friendInitials(name),
          maxLines: 1,
          style: type.label.copyWith(color: colors.textSecondary),
        ),
      ),
    );
  }
}

/// One accepted or blocked friend with the consent or block state beside
/// them (Screen 9; FEAT-010).
///
/// A friend the viewer blocked shows the blocked badge and Unblock in place of
/// consent; a friend who blocked the viewer shows consent none with a quiet
/// unavailable note and no block label.
class FriendRow extends StatelessWidget {
  const FriendRow({
    super.key,
    required this.item,
    required this.currentUserId,
    this.block,
    this.voice,
    this.unavailable = false,
    this.blockedAtLabel,
    this.busy = false,
    this.onBlock,
    this.onUnblock,
    this.onChangeConsent,
    this.onVoice,
    this.onRemove,
    this.showDivider = false,
  });

  final FriendshipListItem item;

  /// The signed-in owner; consent can change only on the friendship side that
  /// granted it, which is the addressee (FEAT-003).
  final String currentUserId;
  final BlockEntity? block;

  /// The caller's voice override for this friend, when one is set
  /// (FEAT-013, Screen 9 Voice badge).
  final FriendshipVoiceEntity? voice;
  final bool unavailable;
  final String? blockedAtLabel;
  final bool busy;
  final VoidCallback? onBlock;
  final VoidCallback? onUnblock;
  final VoidCallback? onChangeConsent;
  final VoidCallback? onVoice;
  final VoidCallback? onRemove;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final name = item.counterpart.displayName;
    final blocked = block != null;
    final canChangeConsent =
        !blocked &&
        !unavailable &&
        item.friendship.status == 'accepted' &&
        item.friendship.addresseeId == currentUserId;
    final canRemove =
        !blocked && !unavailable && item.friendship.status == 'accepted';
    final canChangeVoice = canRemove;

    final detail = blocked
        ? (blockedAtLabel ?? '')
        : unavailable
        ? l10n.friendsUnavailableNote
        : '';

    final row = ConstrainedBox(
      constraints: BoxConstraints(minHeight: sizing.buttonHeight),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space4,
          vertical: spacing.space3,
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            InitialsAvatar(name: name),
            SizedBox(width: spacing.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  MergeSemantics(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          name,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: type.body.copyWith(color: colors.textPrimary),
                        ),
                        SizedBox(height: spacing.space2),
                        Align(
                          alignment: Alignment.centerLeft,
                          child: blocked
                              ? const FriendBlockedBadge()
                              : FriendConsentBadge(
                                  consent: item.friendship.shadowConsent,
                                ),
                        ),
                        if (!blocked && voice != null) ...[
                          SizedBox(height: spacing.space1),
                          Align(
                            alignment: Alignment.centerLeft,
                            child: FriendVoiceBadge(tone: voice!.tone),
                          ),
                        ],
                      ],
                    ),
                  ),
                  if (detail.isNotEmpty) ...[
                    SizedBox(height: spacing.space1),
                    Text(
                      detail,
                      style: type.caption.copyWith(color: colors.textSecondary),
                    ),
                  ],
                ],
              ),
            ),
            if (blocked)
              TextButton(
                onPressed: busy ? null : onUnblock,
                child: Text(l10n.friendsUnblock),
              ),
            if (!unavailable)
              PopupMenuButton<String>(
                tooltip: l10n.friendsBlockMenuLabel(name),
                icon: const Icon(Icons.more_vert),
                enabled: !busy,
                onSelected: (value) {
                  switch (value) {
                    case 'consent':
                      onChangeConsent?.call();
                      break;
                    case 'voice':
                      onVoice?.call();
                      break;
                    case 'remove':
                      onRemove?.call();
                      break;
                    case 'block':
                      onBlock?.call();
                      break;
                    case 'unblock':
                      onUnblock?.call();
                      break;
                  }
                },
                itemBuilder: (context) => [
                  if (blocked)
                    PopupMenuItem(
                      value: 'unblock',
                      child: Text(l10n.friendsUnblock),
                    )
                  else ...[
                    if (canChangeConsent)
                      PopupMenuItem(
                        value: 'consent',
                        child: Text(l10n.friendsChangeConsent),
                      ),
                    if (canChangeVoice)
                      PopupMenuItem(
                        value: 'voice',
                        child: Text(l10n.friendsVoiceMenu),
                      ),
                    if (canRemove)
                      PopupMenuItem(
                        value: 'remove',
                        child: Text(l10n.friendsRemove),
                      ),
                    PopupMenuItem(
                      value: 'block',
                      child: Text(l10n.friendsBlock),
                    ),
                  ],
                ],
              ),
          ],
        ),
      ),
    );

    if (!showDivider) {
      return row;
    }

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        row,
        Divider(height: spacing.space1, color: colors.border),
      ],
    );
  }
}

/// One named group used as a policy scope (Screens 9 and 25).
///
/// The member count is the row's supporting line, and the row opens the group
/// editor when the screen gives it an action.
class FriendGroupRow extends StatelessWidget {
  const FriendGroupRow({
    super.key,
    required this.name,
    this.memberCount,
    this.onTap,
    this.showDivider = false,
  });

  final String name;
  final int? memberCount;
  final VoidCallback? onTap;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;

    return UmbraListRow(
      leading: Icon(
        Icons.group_outlined,
        size: sizing.iconMd,
        color: colors.textSecondary,
      ),
      title: name,
      subtitle: memberCount == null
          ? null
          : groupMemberCountLabel(l10n, memberCount!),
      trailing: onTap == null
          ? null
          : Icon(
              Icons.chevron_right_rounded,
              size: sizing.iconMd,
              color: colors.textSecondary,
            ),
      onTap: onTap,
      showDivider: showDivider,
    );
  }
}

/// The quiet navigation row to Friend Requests (Screen 9, secondary).
class RequestsLink extends StatelessWidget {
  const RequestsLink({
    super.key,
    required this.pendingCount,
    required this.onTap,
  });

  final int pendingCount;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;

    return UmbraListRow(
      leading: Icon(
        Icons.mail_outline,
        size: sizing.iconMd,
        color: colors.textSecondary,
      ),
      title: l10n.friendsRequestsLabel,
      subtitle: pendingCount == 0
          ? l10n.friendsRequestsNone
          : l10n.friendsRequestsPending(pendingCount),
      trailing: Icon(
        Icons.chevron_right_rounded,
        size: sizing.iconMd,
        color: colors.textSecondary,
      ),
      onTap: onTap,
    );
  }
}

/// Loading rows shaped like the accepted friend list, its badge placeholders,
/// and the group section's rows with their count placeholders (Screen 9
/// Loading and Group section Loading).
class FriendsSkeleton extends StatelessWidget {
  const FriendsSkeleton({super.key, this.rows = 4, this.groupRows = 2});

  final int rows;
  final int groupRows;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.friendsLoading,
      child: ExcludeSemantics(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (var index = 0; index < rows; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                children: [
                  UmbraSkeleton(
                    width: sizing.buttonHeight,
                    height: sizing.buttonHeight,
                    borderRadius: UmbraRadii.full,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeleton(height: spacing.space3),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.4,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: sizing.iconSm),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
            SizedBox(height: spacing.space6),
            UmbraSkeleton(
              height: spacing.space3,
              width: spacing.space8,
              borderRadius: UmbraRadii.sm,
            ),
            SizedBox(height: spacing.space3),
            for (var index = 0; index < groupRows; index++) ...[
              if (index > 0) SizedBox(height: spacing.space3),
              Row(
                children: [
                  UmbraSkeleton(
                    width: sizing.iconMd,
                    height: sizing.iconMd,
                    borderRadius: UmbraRadii.sm,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeleton(height: spacing.space3),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.3,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: sizing.iconSm),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// The empty friend illustration for the current colour mode.
///
/// The light and dark files carry their own duotone fills, so the widget only
/// chooses the ledger slot and never recolours the drawing.
class EmptyFriendIllustration extends StatelessWidget {
  const EmptyFriendIllustration({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final asset = isDark
        ? 'assets/empty-friend/dark.svg'
        : 'assets/empty-friend/master.svg';
    // The empty illustration is supporting art, not the screen's focus. It
    // stays modest on the phone classes so the empty state, its action, and
    // the Groups block below all reach the first view (Screen 9 Empty).
    final device = umbraDeviceClassForWidth(MediaQuery.sizeOf(context).width);
    final compact =
        device == UmbraDeviceClass.mobile || device == UmbraDeviceClass.phablet;

    return SvgPicture.asset(
      asset,
      width: compact ? spacing.space8 * 2 : spacing.space8 * 4,
      height: compact ? spacing.space8 * 1.5 : spacing.space8 * 3,
      fit: BoxFit.contain,
      semanticsLabel: l10n.friendsEmptyIllustrationAlt,
    );
  }
}
