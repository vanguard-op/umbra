import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../controllers/group_editor_controller.dart';
import '../../data/friends_models.dart';
import 'friend_rows.dart';

/// The connection state beside one member (Screen 26 Member state).
///
/// It pairs its tint with an icon and a label so colour never carries the
/// meaning alone, and it wraps within the member column instead of
/// overflowing a narrow phone row.
class MemberStateLabel extends StatelessWidget {
  const MemberStateLabel({super.key, required this.connected});

  final bool connected;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final (background, foreground) = connected
        ? (colors.sage100, colors.sage700)
        : (colors.clay100, colors.clay700);

    return DecoratedBox(
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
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
              connected ? Icons.check_circle_outline : Icons.link_off,
              size: sizing.iconSm,
              color: foreground,
            ),
            SizedBox(width: spacing.space1),
            Flexible(
              child: Text(
                connected
                    ? l10n.groupEditorConnected
                    : l10n.groupEditorNotConnected,
                maxLines: 2,
                style: type.caption.copyWith(color: foreground),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The neutral avatar for a member whose friendship is no longer accepted.
///
/// It carries no initials, so a former friend's name and identifier never
/// reappear through the avatar (Screen 26 Member row).
class _FormerFriendAvatar extends StatelessWidget {
  const _FormerFriendAvatar();

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final size = sizing.buttonHeight;

    return ExcludeSemantics(
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: colors.surfaceSecondary,
          shape: BoxShape.circle,
        ),
        child: Icon(
          Icons.person_off_outlined,
          size: sizing.iconMd,
          color: colors.textSecondary,
        ),
      ),
    );
  }
}

/// One member of a group with the connection state that is the group editor's
/// visual focus (Screen 26 Member row and Member state).
///
/// A member who is no longer an accepted friend keeps their row and gains a
/// not-connected label plus the note that their rules wait for a new
/// friendship.
class GroupMemberRow extends StatelessWidget {
  const GroupMemberRow({
    super.key,
    required this.member,
    required this.busy,
    this.onRemove,
    this.showDivider = false,
  });

  final GroupMemberView member;
  final bool busy;
  final VoidCallback? onRemove;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final name = member.displayName ?? l10n.groupEditorFormerFriend;

    final row = ConstrainedBox(
      constraints: BoxConstraints(minHeight: sizing.buttonHeight),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space4,
          vertical: spacing.space3,
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: EdgeInsets.only(top: spacing.space1),
              child: member.connected
                  ? InitialsAvatar(name: name)
                  : const _FormerFriendAvatar(),
            ),
            SizedBox(width: spacing.space3),
            Expanded(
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
                  MemberStateLabel(connected: member.connected),
                  if (!member.connected) ...[
                    SizedBox(height: spacing.space1),
                    Text(
                      l10n.groupEditorNotConnectedNote,
                      style: type.caption.copyWith(color: colors.textSecondary),
                    ),
                  ],
                ],
              ),
            ),
            SizedBox(width: spacing.space1),
            IconButton(
              tooltip: l10n.groupEditorRemoveMember,
              icon: const Icon(Icons.person_remove_outlined),
              onPressed: busy ? null : onRemove,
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

/// The Add member sheet: the accepted friends who are not in the group yet,
/// one add action each (Screen 26 Add member).
///
/// It closes with the added friend so the editor can name them in its
/// confirmation. A failed add keeps the sheet open with an inline error and a
/// retry for the same friend.
class AddMemberSheet extends StatefulWidget {
  const AddMemberSheet({super.key, required this.friends, required this.onAdd});

  final List<FriendshipListItem> friends;
  final Future<GroupWriteResult> Function(String userId) onAdd;

  static Future<FriendshipListItem?> show(
    BuildContext context, {
    required List<FriendshipListItem> friends,
    required Future<GroupWriteResult> Function(String userId) onAdd,
  }) {
    return showModalBottomSheet<FriendshipListItem>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => AddMemberSheet(friends: friends, onAdd: onAdd),
    );
  }

  @override
  State<AddMemberSheet> createState() => _AddMemberSheetState();
}

class _AddMemberSheetState extends State<AddMemberSheet> {
  String? _busyId;
  String? _failedId;

  Future<void> _add(FriendshipListItem friend) async {
    if (_busyId != null) {
      return;
    }
    setState(() {
      _busyId = friend.counterpart.id;
      _failedId = null;
    });
    final result = await widget.onAdd(friend.counterpart.id);
    if (!mounted) {
      return;
    }
    if (result.status == GroupWriteStatus.success) {
      Navigator.of(context).pop(friend);
      return;
    }
    setState(() {
      _busyId = null;
      _failedId = friend.counterpart.id;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final busy = _busyId != null;

    final Widget body;
    if (widget.friends.isEmpty) {
      body = Text(
        l10n.groupEditorAddSheetEmpty,
        style: type.body.copyWith(color: colors.textSecondary),
      );
    } else {
      body = ConstrainedBox(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.sizeOf(context).height * 0.5,
        ),
        child: ListView.separated(
          shrinkWrap: true,
          itemCount: widget.friends.length,
          separatorBuilder: (context, index) =>
              Divider(height: spacing.space1, color: colors.border),
          itemBuilder: (context, index) {
            final friend = widget.friends[index];
            final adding = _busyId == friend.counterpart.id;
            return UmbraListRow(
              leading: InitialsAvatar(name: friend.counterpart.displayName),
              title: friend.counterpart.displayName,
              trailing: adding
                  ? SizedBox(
                      width: sizing.iconMd,
                      height: sizing.iconMd,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: colors.dusk700,
                      ),
                    )
                  : TextButton(
                      onPressed: busy ? null : () => _add(friend),
                      child: Text(l10n.groupEditorAddAction),
                    ),
              onTap: busy ? null : () => _add(friend),
            );
          },
        ),
      );
    }

    return UmbraSheet(
      title: l10n.groupEditorAddSheetTitle,
      subtitle: l10n.groupEditorAddSheetSubtitle,
      actions: [
        UmbraButton(
          label: l10n.groupEditorAddSheetDismiss,
          variant: UmbraButtonVariant.ghost,
          onPressed: busy ? null : () => Navigator.of(context).pop(),
        ),
      ],
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          body,
          if (_failedId != null) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.groupEditorAddError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
              actionLabel: l10n.retryLabel,
              onAction: () {
                for (final friend in widget.friends) {
                  if (friend.counterpart.id == _failedId) {
                    _add(friend);
                    break;
                  }
                }
              },
            ),
          ],
        ],
      ),
    );
  }
}
