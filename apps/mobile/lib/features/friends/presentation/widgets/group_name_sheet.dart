import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/friend_group_format.dart';

/// The shared Group name sheet Screens 9, 13, and 25 open to name a new group
/// (FEAT-005, Flow 10).
///
/// It owns the typed name and the sheet's Open, Saving, Duplicate name,
/// Invalid name, and Error states. It validates the 60-character bound and a
/// duplicate against [existingNames] before it calls [onCreate], then closes
/// with the created value so the caller can open its editor or select it as a
/// scope. [T] lets Screen 13 receive its policy-side group value.
class GroupNameSheet<T> extends StatefulWidget {
  const GroupNameSheet({
    super.key,
    required this.existingNames,
    required this.onCreate,
  });

  /// Every other group's label, so a duplicate can be named inline.
  final List<String> existingNames;

  /// Creates the group; throwing [ApiException] keeps the sheet open with its
  /// inline error and the entered name.
  final Future<T> Function(String name) onCreate;

  static Future<T?> show<T>(
    BuildContext context, {
    required List<String> existingNames,
    required Future<T> Function(String name) onCreate,
  }) {
    return showModalBottomSheet<T>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) =>
          GroupNameSheet<T>(existingNames: existingNames, onCreate: onCreate),
    );
  }

  @override
  State<GroupNameSheet<T>> createState() => _GroupNameSheetState<T>();
}

class _GroupNameSheetState<T> extends State<GroupNameSheet<T>> {
  final _controller = TextEditingController();
  bool _touched = false;
  bool _saving = false;
  bool _failed = false;
  bool _taken = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  GroupNameCheck get _check =>
      checkGroupName(_controller.text, takenNames: widget.existingNames);

  bool get _canSave => _check.isValid && !_saving;

  String? get _errorText {
    if (_taken) {
      return AppLocalizations.of(context).friendGroupsNameTaken;
    }
    if (!_touched) {
      return null;
    }
    return groupNameErrorText(AppLocalizations.of(context), _check);
  }

  Future<void> _submit() async {
    if (!_canSave) {
      return;
    }
    setState(() {
      _saving = true;
      _failed = false;
      _taken = false;
    });
    try {
      final created = await widget.onCreate(_controller.text.trim());
      if (!mounted) {
        return;
      }
      Navigator.of(context).pop(created);
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }
      setState(() {
        _saving = false;
        if (error.failure is ConflictFailure) {
          _taken = true;
        } else {
          _failed = true;
        }
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return UmbraSheet(
      title: l10n.friendGroupsNameSheetTitle,
      subtitle: l10n.friendGroupsNameSheetSubtitle,
      actions: [
        UmbraButton(
          label: l10n.friendGroupsCancel,
          variant: UmbraButtonVariant.ghost,
          onPressed: _saving ? null : () => Navigator.of(context).pop(),
        ),
        UmbraButton(
          label: l10n.friendGroupsSave,
          loading: _saving,
          onPressed: _canSave ? _submit : null,
        ),
      ],
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          UmbraField(
            label: l10n.friendGroupsNameLabel,
            hint: l10n.friendGroupsNameHint,
            errorText: _errorText,
            controller: _controller,
            autofocus: true,
            enabled: !_saving,
            maxLength: friendGroupNameMaxLength,
            textInputAction: TextInputAction.done,
            onChanged: (_) => setState(() {
              _touched = true;
              _taken = false;
              _failed = false;
            }),
            onSubmitted: (_) => _submit(),
          ),
          if (_failed) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.friendGroupsCreateError,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
              actionLabel: l10n.retryLabel,
              onAction: _submit,
            ),
          ],
        ],
      ),
    );
  }
}
