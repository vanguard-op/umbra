import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/memory_models.dart';

/// Delete confirmation for Screen 17 (FEAT-002).
///
/// It explains the effect the screen declares: the shadow stops using the
/// memory immediately, and it leaves retrieval within seven days.
class MemoryDeleteDialog extends StatefulWidget {
  const MemoryDeleteDialog({
    super.key,
    required this.memory,
    required this.onConfirm,
  });

  final ShadowMemory memory;
  final Future<ApiFailure?> Function() onConfirm;

  @override
  State<MemoryDeleteDialog> createState() => _MemoryDeleteDialogState();
}

class _MemoryDeleteDialogState extends State<MemoryDeleteDialog> {
  bool _busy = false;
  ApiFailure? _failure;

  Future<void> _confirm() async {
    setState(() {
      _busy = true;
      _failure = null;
    });
    final failure = await widget.onConfirm();
    if (!mounted) {
      return;
    }
    if (failure == null) {
      Navigator.of(context).pop(true);
      return;
    }
    setState(() {
      _busy = false;
      _failure = failure;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return AlertDialog(
      title: Text(l10n.memoryDeleteTitle),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.memoryDeleteBody),
          if (_failure != null) ...[
            SizedBox(height: space.space3),
            UmbraInlineError(
              message: l10n.memoryDeleteError,
              retryLabel: l10n.retryLabel,
              onRetry: _busy ? () {} : _confirm,
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(false),
          child: Text(l10n.memoryDeleteCancel),
        ),
        FilledButton(
          style: FilledButton.styleFrom(backgroundColor: colors.crimson700),
          onPressed: _busy ? null : _confirm,
          child: _busy
              ? SizedBox(
                  width: tokens.sizing.iconSm,
                  height: tokens.sizing.iconSm,
                  child: const CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.memoryDeleteConfirm),
        ),
      ],
    );
  }
}
