import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';

/// A themed confirmation dialog.
///
/// The opening scope supplies the labels and owns the result: [show] closes
/// with `true` on confirm and `false` on cancel. A destructive confirm uses
/// the error fill for its text.
class UmbraDialog extends StatelessWidget {
  const UmbraDialog({
    super.key,
    required this.title,
    required this.content,
    required this.cancelLabel,
    this.confirmLabel,
    this.onCancel,
    this.onConfirm,
    this.destructive = false,
    this.scrollable = true,
  });

  final String title;
  final Widget content;
  final String cancelLabel;
  final String? confirmLabel;
  final VoidCallback? onCancel;
  final VoidCallback? onConfirm;
  final bool destructive;
  final bool scrollable;

  /// Shows the dialog and returns the caller's decision.
  static Future<bool?> show(
    BuildContext context, {
    required String title,
    required Widget content,
    required String cancelLabel,
    String? confirmLabel,
    bool destructive = false,
    bool barrierDismissible = true,
  }) {
    return showDialog<bool>(
      context: context,
      barrierDismissible: barrierDismissible,
      builder: (dialogContext) => UmbraDialog(
        title: title,
        content: content,
        cancelLabel: cancelLabel,
        confirmLabel: confirmLabel,
        destructive: destructive,
        onCancel: () => Navigator.of(dialogContext).pop(false),
        onConfirm: confirmLabel == null
            ? null
            : () => Navigator.of(dialogContext).pop(true),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final confirmColor = destructive ? colors.crimson700 : colors.dusk700;

    return AlertDialog(
      title: Text(title),
      content: content,
      scrollable: scrollable,
      actions: [
        TextButton(
          onPressed: onCancel ?? () => Navigator.of(context).pop(false),
          child: Text(cancelLabel),
        ),
        if (confirmLabel != null)
          TextButton(
            onPressed: onConfirm ?? () => Navigator.of(context).pop(true),
            style: TextButton.styleFrom(foregroundColor: confirmColor),
            child: Text(confirmLabel!),
          ),
      ],
    );
  }
}
