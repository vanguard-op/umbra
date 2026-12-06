import 'package:flutter/material.dart';

import '../../../../core/widgets/umbra_dialog.dart';
import '../../../../l10n/app_localizations.dart';

/// The Screen 17 delete confirmation. It explains the effect of removal and
/// returns the owner's decision to the scope that opened it (FEAT-002).
abstract final class MemoryDeleteDialog {
  static Future<bool?> show(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return UmbraDialog.show(
      context,
      title: l10n.memoryDeleteTitle,
      content: Text(l10n.memoryDeleteBody),
      cancelLabel: l10n.memoryDeleteCancel,
      confirmLabel: l10n.memoryDeleteConfirm,
      destructive: true,
    );
  }
}
