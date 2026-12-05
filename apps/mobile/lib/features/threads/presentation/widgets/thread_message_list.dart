import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';
import 'thread_notices.dart';

/// The message history for Screen 8 (FEAT-004, FEAT-009, FEAT-011).
///
/// Shadow messages carry the agent badge and the person they speak for, the
/// latest agent message is the screen's visual focus, and a held or blocked
/// message is visible only to its sender with the reason and a support path.
class ThreadMessageList extends StatelessWidget {
  const ThreadMessageList({
    super.key,
    required this.data,
    required this.currentUserId,
    required this.onContactSupport,
    this.focusedMessageKey,
  });

  final ThreadData data;
  final String currentUserId;
  final VoidCallback onContactSupport;

  /// The key the screen scrolls into view so the latest agent message owns the
  /// first view.
  final GlobalKey? focusedMessageKey;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final ordered = chronologicalThreadMessages(data.messages);
    if (ordered.isEmpty) {
      return UmbraEmptyState(
        icon: Icons.forum_outlined,
        headline: l10n.threadEmptyTitle,
        body: l10n.threadEmptyBody,
        compact: true,
      );
    }

    final latest = latestVisibleShadowMessage(
      ordered,
      currentUserId: currentUserId,
      shadows: data.detail.shadows,
    );

    return Semantics(
      container: true,
      label: l10n.threadMessagesRegion,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final item in ordered) ...[
            _MessageRow(
              key: item.message.id == latest?.id ? focusedMessageKey : null,
              item: item,
              data: data,
              currentUserId: currentUserId,
              onContactSupport: onContactSupport,
            ),
            SizedBox(height: context.umbraSpace.space4),
          ],
        ],
      ),
    );
  }
}

class _MessageRow extends StatelessWidget {
  const _MessageRow({
    super.key,
    required this.item,
    required this.data,
    required this.currentUserId,
    required this.onContactSupport,
  });

  final ThreadMessageItem item;
  final ThreadData data;
  final String currentUserId;
  final VoidCallback onContactSupport;

  @override
  Widget build(BuildContext context) {
    final message = item.message;
    final own = isOwnMessage(message, currentUserId, data.detail.shadows);
    final held = isHeldOrBlocked(message);
    if (held && !own) {
      // A withheld message is visible only to its sender (FEAT-011).
      return const SizedBox.shrink();
    }
    if (message.senderType == 'system') {
      return _SystemMessage(message: message);
    }
    return Semantics(
      liveRegion: message.senderType == 'shadow',
      child: _BubbleRow(
        item: item,
        data: data,
        own: own,
        currentUserId: currentUserId,
        onContactSupport: onContactSupport,
      ),
    );
  }
}

class _SystemMessage extends StatelessWidget {
  const _SystemMessage({required this.message});

  final ThreadMessageEntity message;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;

    return Center(
      child: Column(
        children: [
          Container(
            constraints: BoxConstraints(maxWidth: space.space8 * 7),
            padding: EdgeInsets.symmetric(
              horizontal: space.space3,
              vertical: space.space2,
            ),
            decoration: BoxDecoration(
              color: colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.md),
            ),
            child: Text(
              message.body,
              textAlign: TextAlign.center,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            formatThreadMessageTime(context, message.createdAt),
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}

class _BubbleRow extends StatelessWidget {
  const _BubbleRow({
    required this.item,
    required this.data,
    required this.own,
    required this.currentUserId,
    required this.onContactSupport,
  });

  final ThreadMessageItem item;
  final ThreadData data;
  final bool own;
  final String currentUserId;
  final VoidCallback onContactSupport;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;
    final type = tokens.typography;
    final message = item.message;
    final isAgent = message.senderType == 'shadow';
    ThreadShadow? shadow;
    if (isAgent) {
      for (final candidate in data.detail.shadows) {
        if (candidate.id == message.senderShadowId) {
          shadow = candidate;
          break;
        }
      }
    }

    final alignment = own ? CrossAxisAlignment.end : CrossAxisAlignment.start;
    final background = own ? colors.dusk100 : colors.surfaceSecondary;
    final border = own ? colors.dusk300 : colors.border;
    final textColor = own ? colors.dusk900 : colors.textPrimary;

    final queued = data.queuedMessageIds.contains(message.id);
    final pending = data.pendingMessageIds.contains(message.id);

    return Column(
      crossAxisAlignment: alignment,
      children: [
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: space.space8 * 8),
          child: Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: background,
              borderRadius: BorderRadius.circular(UmbraRadii.lg),
              border: Border.all(
                color: isAgent ? colors.dusk300 : border,
                width: 1,
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: space.space2,
                  runSpacing: space.space1,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    if (isAgent)
                      UmbraStatusBadge(
                        label: l10n.threadAgentBadge,
                        tone: UmbraBadgeTone.accent,
                      ),
                    Text(
                      _senderName(l10n, message, shadow),
                      style: type.label.copyWith(
                        color: textColor,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    if (isAgent && shadow != null)
                      Text(
                        l10n.threadForOwner(
                          _ownerName(shadow, data.detail.users) ??
                              l10n.threadFallbackOwner,
                        ),
                        style: type.caption.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    Text(
                      formatThreadMessageTime(context, message.createdAt),
                      style: type.caption.copyWith(color: colors.textSecondary),
                    ),
                    if (pending)
                      UmbraStatusBadge(
                        label: l10n.threadSending,
                        tone: UmbraBadgeTone.warning,
                      ),
                    if (queued)
                      UmbraStatusBadge(
                        label: l10n.threadQueuedBadge,
                        tone: UmbraBadgeTone.warning,
                      ),
                    if (message.status == 'failed')
                      UmbraStatusBadge(
                        label: l10n.threadNotSent,
                        tone: UmbraBadgeTone.danger,
                      ),
                    if (message.status == 'held')
                      UmbraStatusBadge(
                        label: l10n.threadHeld,
                        tone: UmbraBadgeTone.warning,
                      ),
                    if (message.status == 'blocked')
                      UmbraStatusBadge(
                        label: l10n.threadBlocked,
                        tone: UmbraBadgeTone.danger,
                      ),
                  ],
                ),
                SizedBox(height: space.space2),
                Text(
                  message.body,
                  style: type.bodyLg.copyWith(color: textColor),
                ),
              ],
            ),
          ),
        ),
        if (isHeldOrBlocked(message)) ...[
          SizedBox(height: space.space2),
          ConstrainedBox(
            constraints: BoxConstraints(maxWidth: space.space8 * 8),
            child: _HeldNotice(item: item, onContactSupport: onContactSupport),
          ),
        ],
      ],
    );
  }

  String _senderName(
    AppLocalizations l10n,
    ThreadMessageEntity message,
    ThreadShadow? shadow,
  ) {
    if (message.senderType == 'system') {
      return l10n.threadSystemSender;
    }
    if (message.senderUserId == currentUserId) {
      return l10n.threadYouSender;
    }
    if (message.disclosureLabel.isNotEmpty) {
      return message.disclosureLabel;
    }
    if (message.senderUserId != null) {
      for (final user in data.detail.users) {
        if (user.id == message.senderUserId) {
          return user.displayName;
        }
      }
    }
    if (shadow != null) {
      return shadow.name;
    }
    return l10n.threadFallbackOwner;
  }

  String? _ownerName(ThreadShadow shadow, List<ThreadUserSummary> users) {
    for (final user in users) {
      if (user.id == shadow.userId) {
        return user.displayName;
      }
    }
    return null;
  }
}

class _HeldNotice extends StatelessWidget {
  const _HeldNotice({required this.item, required this.onContactSupport});

  final ThreadMessageItem item;
  final VoidCallback onContactSupport;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final hold = item.hold;
    final blocked =
        hold?.status == 'blocked' || item.message.status == 'blocked';
    final status = hold?.status ?? (blocked ? 'blocked' : 'held');
    final severity = formatThreadSeverity(hold?.severity, l10n.localeName);

    return ThreadNoticeCard(
      title: blocked ? l10n.threadBlockedTitle : l10n.threadHeldTitle,
      tone: blocked ? ThreadNoticeTone.danger : ThreadNoticeTone.warning,
      body: blocked ? l10n.threadBlockedBody : l10n.threadHeldBody,
      action: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _DetailRow(
            label: l10n.threadCategoryLabel,
            value: threadHoldCategoryLabel(l10n, hold?.category),
          ),
          if (hold != null)
            _DetailRow(
              label: l10n.threadSeverityLabel,
              value: severity.isEmpty ? l10n.threadSeverityUnknown : severity,
            ),
          _DetailRow(
            label: l10n.threadStatusLabel,
            value: threadHoldStatusLabel(l10n, status),
          ),
          _DetailRow(
            label: l10n.threadReasonLabel,
            value: hold?.reason.isNotEmpty == true
                ? hold!.reason
                : blocked
                ? l10n.threadGenericBlockedReason
                : l10n.threadGenericHeldReason,
          ),
          SizedBox(height: space.space2),
          TextButton(
            onPressed: onContactSupport,
            style: TextButton.styleFrom(
              foregroundColor: colors.dusk700,
              padding: EdgeInsets.symmetric(
                horizontal: space.space2,
                vertical: space.space2,
              ),
              minimumSize: Size(0, tokens.sizing.buttonHeight),
            ),
            child: Text(l10n.threadContactSupport),
          ),
        ],
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;
    final gap = space.space1;
    return Padding(
      padding: EdgeInsets.only(bottom: gap),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: space.space8 * 2,
            child: Text(
              label,
              style: type.caption.copyWith(
                color: colors.textSecondary,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: type.caption.copyWith(color: colors.textPrimary),
            ),
          ),
        ],
      ),
    );
  }
}
