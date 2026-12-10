import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';
import '../thread_format.dart';

/// The agent icon and shadow name that open the sender's shadow profile
/// (Screen 28 Message header; FEAT-009).
///
/// The icon and the name are one control so either one a reader taps opens
/// the same profile, and the accessibility label says that it is a button.
class _AgentHeaderIdentity extends StatelessWidget {
  const _AgentHeaderIdentity({
    required this.name,
    required this.openLabel,
    this.onTap,
  });

  final String name;
  final String openLabel;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final content = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          Icons.smart_toy_outlined,
          size: sizing.iconSm,
          color: colors.dusk700,
        ),
        SizedBox(width: spacing.space1),
        Flexible(
          child: Text(
            name,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: type.label.copyWith(color: colors.textPrimary),
          ),
        ),
      ],
    );

    if (onTap == null) {
      return content;
    }

    return Semantics(
      container: true,
      button: true,
      label: openLabel,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(UmbraRadii.sm),
          child: Padding(
            padding: EdgeInsets.symmetric(
              vertical: spacing.space1,
              horizontal: spacing.space1,
            ),
            child: ExcludeSemantics(child: content),
          ),
        ),
      ),
    );
  }
}

/// One message block (Screen 8 Message list).
///
/// The latest visible agent message is the one lifted surface on the screen; a
/// held or blocked message keeps its place and carries its reason and status
/// beneath it (FEAT-009, FEAT-011).
class ThreadMessageTile extends StatelessWidget {
  const ThreadMessageTile({
    super.key,
    required this.item,
    required this.data,
    required this.currentUserId,
    required this.showHeader,
    required this.focused,
    required this.onContactSupport,
    required this.onOpenProfile,
  });

  final ThreadMessageItem item;
  final ThreadData data;
  final String currentUserId;
  final bool showHeader;
  final bool focused;
  final VoidCallback onContactSupport;

  /// Opens the shadow profile of this message's sending shadow (Screen 28
  /// Message header; FEAT-009).
  final ValueChanged<String> onOpenProfile;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final message = item.message;
    final shadow = message.senderType == 'shadow';
    // Only a human message from the reader sits on the right and reads You;
    // every agent message, including the reader's own shadow, stays left with
    // the agent badge, its disclosure label, and For {owner} (Screen 8
    // Message header).
    final own =
        !shadow && isOwnMessage(message, currentUserId, data.detail.shadows);
    final status = message.status;
    final held = status == 'held' || status == 'blocked';
    final sending = data.pendingMessageIds.contains(message.id);
    final queued = data.queuedMessageIds.contains(message.id);
    final failed = status == 'failed';
    final badge = queued
        ? l10n.threadQueuedBadge
        : sending
        ? l10n.threadSending
        : failed
        ? l10n.threadNotSent
        : held
        ? messageStatusLabel(l10n, status)
        : null;
    final badgeTone = held
        ? UmbraBadgeTone.danger
        : failed
        ? UmbraBadgeTone.danger
        : queued
        ? UmbraBadgeTone.warning
        : UmbraBadgeTone.neutral;

    final block = Padding(
      padding: EdgeInsets.symmetric(
        horizontal: focused ? spacing.space4 : 0,
        vertical: focused ? spacing.space4 : spacing.space2,
      ),
      child: Column(
        crossAxisAlignment: own
            ? CrossAxisAlignment.end
            : CrossAxisAlignment.start,
        children: [
          if (showHeader)
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space1,
              crossAxisAlignment: WrapCrossAlignment.center,
              alignment: own ? WrapAlignment.end : WrapAlignment.start,
              children: [
                if (shadow)
                  _AgentHeaderIdentity(
                    name: threadSenderLabel(item, data, currentUserId, l10n),
                    openLabel: l10n.threadProfileOpen(
                      threadSenderLabel(item, data, currentUserId, l10n),
                    ),
                    onTap: message.senderShadowId == null
                        ? null
                        : () => onOpenProfile(message.senderShadowId!),
                  )
                else
                  Text(
                    threadSenderLabel(item, data, currentUserId, l10n),
                    style: type.label.copyWith(color: colors.textPrimary),
                  ),
                Text(
                  formatMessageTime(l10n, message.createdAt),
                  style: type.caption.copyWith(color: colors.textSecondary),
                ),
              ],
            ),
          if (showHeader && shadow)
            Padding(
              padding: EdgeInsets.only(top: spacing.space1),
              child: Text(
                threadShadowOwner(item, data, l10n) ?? '',
                style: type.caption.copyWith(color: colors.textSecondary),
              ),
            ),
          if (showHeader) SizedBox(height: spacing.space2),
          Align(
            alignment: own ? Alignment.centerRight : Alignment.centerLeft,
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: MediaQuery.sizeOf(context).width * 0.86,
              ),
              child: Text(
                message.body,
                textAlign: own ? TextAlign.end : TextAlign.start,
                style: type.bodyLg.copyWith(color: colors.textPrimary),
              ),
            ),
          ),
          if (badge != null) ...[
            SizedBox(height: spacing.space2),
            FlexibleBadge(
              label: badge,
              tone: badgeTone,
              icon: Icons.info_outline,
            ),
          ],
          if (item.hold != null) ...[
            SizedBox(height: spacing.space3),
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space1,
              children: [
                FlexibleBadge(
                  label: holdCategoryLabel(l10n, item.hold!.category),
                  tone: held ? UmbraBadgeTone.danger : UmbraBadgeTone.warning,
                ),
                FlexibleBadge(
                  label: holdStatusLabel(l10n, item.hold!.status),
                  tone: UmbraBadgeTone.warning,
                  icon: Icons.pause_circle_outline,
                ),
              ],
            ),
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: item.hold!.reason.trim().isEmpty
                  ? status == 'blocked'
                        ? l10n.threadGenericBlockedReason
                        : l10n.threadGenericHeldReason
                  : item.hold!.reason,
              tone: status == 'blocked'
                  ? UmbraNoticeTone.danger
                  : UmbraNoticeTone.warning,
              icon: status == 'blocked'
                  ? Icons.block_outlined
                  : Icons.pause_circle_outline,
              actionLabel: l10n.threadContactSupport,
              onAction: onContactSupport,
            ),
          ],
        ],
      ),
    );

    final content = focused
        ? DecoratedBox(
            decoration: BoxDecoration(
              color: colors.dusk100,
              borderRadius: BorderRadius.circular(UmbraRadii.md),
              border: Border.all(color: colors.dusk300),
            ),
            child: block,
          )
        : block;

    return Semantics(
      container: true,
      liveRegion: focused && !own,
      child: content,
    );
  }
}
