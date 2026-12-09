import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/friends_controller.dart';

/// The Screen 9 remove-friend confirmation (FEAT-003, Flow 9).
///
/// It states the consequence before any call: both shadows stop contacting
/// each other, every open conversation closes, and reconnecting needs a new
/// request or invite. A failed removal keeps the dialog open and the
/// friendship unchanged.
class FriendRemoveDialog extends ConsumerStatefulWidget {
  const FriendRemoveDialog({
    super.key,
    required this.name,
    required this.friendshipId,
  });

  final String name;
  final String friendshipId;

  static Future<bool?> show(
    BuildContext context, {
    required String name,
    required String friendshipId,
  }) {
    return showDialog<bool>(
      context: context,
      builder: (dialogContext) =>
          FriendRemoveDialog(name: name, friendshipId: friendshipId),
    );
  }

  @override
  ConsumerState<FriendRemoveDialog> createState() => _FriendRemoveDialogState();
}

class _FriendRemoveDialogState extends ConsumerState<FriendRemoveDialog> {
  bool _busy = false;
  bool _failed = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return UmbraDialog(
      title: l10n.friendsRemoveTitle(widget.name),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.friendsRemoveBody),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendsRemoveError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
      cancelLabel: l10n.friendsRemoveCancel,
      confirmLabel: l10n.friendsRemoveConfirm,
      destructive: true,
      onCancel: _busy ? () {} : () => Navigator.of(context).pop(false),
      onConfirm: _busy ? () {} : _confirm,
    );
  }

  Future<void> _confirm() async {
    if (_busy) {
      return;
    }
    setState(() {
      _busy = true;
      _failed = false;
    });
    final result = await ref
        .read(friendsControllerProvider.notifier)
        .removeFriend(friendshipId: widget.friendshipId);
    if (!mounted) {
      return;
    }
    if (result.status == FriendsWriteStatus.failure) {
      setState(() {
        _busy = false;
        _failed = true;
      });
      return;
    }
    Navigator.of(context).pop(true);
  }
}
