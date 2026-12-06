import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/friends_controller.dart';

/// The Screen 9 block confirmation (FEAT-010).
///
/// The dialog stays open with an inline error when the block fails to save, so
/// the row and any open thread stay unchanged.
class FriendBlockDialog extends ConsumerStatefulWidget {
  const FriendBlockDialog({
    super.key,
    required this.name,
    required this.userId,
  });

  final String name;
  final String userId;

  static Future<bool?> show(
    BuildContext context, {
    required String name,
    required String userId,
  }) {
    return showDialog<bool>(
      context: context,
      builder: (dialogContext) => FriendBlockDialog(name: name, userId: userId),
    );
  }

  @override
  ConsumerState<FriendBlockDialog> createState() => _FriendBlockDialogState();
}

class _FriendBlockDialogState extends ConsumerState<FriendBlockDialog> {
  bool _busy = false;
  bool _failed = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return UmbraDialog(
      title: l10n.friendsBlockTitle(widget.name),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.friendsBlockBody),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendsBlockError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
      cancelLabel: l10n.friendsBlockCancel,
      confirmLabel: l10n.friendsBlockConfirm,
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
        .blockFriend(userId: widget.userId);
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
