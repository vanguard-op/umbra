import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';

/// The Screen 8 block confirmation (FEAT-010).
///
/// Confirm stays in the dialog while the block saves; a failed save shows an
/// inline error and leaves the thread open and contact unchanged.
class ThreadBlockDialog extends ConsumerStatefulWidget {
  const ThreadBlockDialog({
    super.key,
    required this.threadId,
    required this.name,
  });

  final String threadId;
  final String name;

  static Future<bool?> show(
    BuildContext context, {
    required String threadId,
    required String name,
  }) {
    return showDialog<bool>(
      context: context,
      builder: (dialogContext) =>
          ThreadBlockDialog(threadId: threadId, name: name),
    );
  }

  @override
  ConsumerState<ThreadBlockDialog> createState() => _ThreadBlockDialogState();
}

class _ThreadBlockDialogState extends ConsumerState<ThreadBlockDialog> {
  bool _busy = false;
  bool _failed = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return UmbraDialog(
      title: l10n.threadBlockTitle(widget.name),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.threadBlockBody),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.threadBlockError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
      cancelLabel: l10n.threadBlockCancel,
      confirmLabel: l10n.threadBlockConfirm,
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
        .read(threadControllerProvider(widget.threadId).notifier)
        .blockPerson();
    if (!mounted) {
      return;
    }
    if (result.failure != null) {
      setState(() {
        _busy = false;
        _failed = true;
      });
      return;
    }
    Navigator.of(context).pop(true);
  }
}
