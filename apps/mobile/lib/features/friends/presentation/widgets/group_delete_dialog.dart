import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/group_editor_controller.dart';

/// The Screen 26 delete confirmation.
///
/// It names the memberships and the group-scoped rules the delete removes.
/// The dialog stays open with an inline error when the delete fails, and
/// explains the C-001 conflict when a rule still scopes to the group.
class GroupDeleteDialog extends ConsumerStatefulWidget {
  const GroupDeleteDialog({
    super.key,
    required this.groupId,
    required this.groupName,
    required this.memberCount,
    required this.ruleCount,
  });

  final String groupId;
  final String groupName;
  final int memberCount;

  /// Null when the rule read failed, so the body never claims no rule exists.
  final int? ruleCount;

  static Future<bool?> show(
    BuildContext context, {
    required String groupId,
    required String groupName,
    required int memberCount,
    required int? ruleCount,
  }) {
    return showDialog<bool>(
      context: context,
      builder: (context) => GroupDeleteDialog(
        groupId: groupId,
        groupName: groupName,
        memberCount: memberCount,
        ruleCount: ruleCount,
      ),
    );
  }

  @override
  ConsumerState<GroupDeleteDialog> createState() => _GroupDeleteDialogState();
}

class _GroupDeleteDialogState extends ConsumerState<GroupDeleteDialog> {
  bool _busy = false;
  bool _failed = false;
  bool _conflict = false;

  Future<void> _confirm() async {
    if (_busy) {
      return;
    }
    setState(() {
      _busy = true;
      _failed = false;
      _conflict = false;
    });
    final result = await ref
        .read(groupEditorControllerProvider(widget.groupId).notifier)
        .deleteGroup();
    if (!mounted) {
      return;
    }
    switch (result.status) {
      case GroupWriteStatus.success:
        Navigator.of(context).pop(true);
      case GroupWriteStatus.conflict:
        setState(() {
          _busy = false;
          _conflict = true;
        });
      case GroupWriteStatus.failure:
        setState(() {
          _busy = false;
          _failed = true;
        });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final memberships = l10n.groupEditorDeleteMemberships(widget.memberCount);
    final rules = widget.ruleCount == null
        ? l10n.groupEditorDeleteRulesUnknown
        : l10n.groupEditorDeleteRules(widget.ruleCount!);

    return UmbraDialog(
      title: l10n.groupEditorDeleteTitle(widget.groupName),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.groupEditorDeleteBody(widget.groupName, memberships, rules),
          ),
          if (_conflict) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.groupEditorDeleteConflict,
              tone: UmbraNoticeTone.warning,
              liveRegion: true,
            ),
          ],
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.groupEditorDeleteError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
      cancelLabel: l10n.groupEditorDeleteCancel,
      confirmLabel: l10n.groupEditorDeleteConfirm,
      destructive: true,
      onCancel: _busy ? () {} : () => Navigator.of(context).pop(false),
      onConfirm: _busy ? () {} : _confirm,
    );
  }
}
