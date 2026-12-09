import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/privacy_controller.dart';

/// The result the screen acts on after the confirmation closes.
enum DeleteAccountOutcome { cancelled, deleted, sessionExpired }

/// Screen 24's delete-account confirmation (FEAT-015).
///
/// The consequence list owns the dialog. Confirm stays in the dialog while the
/// request is in flight; a refused request shows an inline error and leaves the
/// account untouched, and an expired session closes the dialog so the screen
/// can offer sign-in again.
class DeleteAccountDialog extends ConsumerStatefulWidget {
  const DeleteAccountDialog({super.key});

  static Future<DeleteAccountOutcome> show(BuildContext context) async {
    final outcome = await showDialog<DeleteAccountOutcome>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => const DeleteAccountDialog(),
    );
    return outcome ?? DeleteAccountOutcome.cancelled;
  }

  @override
  ConsumerState<DeleteAccountDialog> createState() =>
      _DeleteAccountDialogState();
}

class _DeleteAccountDialogState extends ConsumerState<DeleteAccountDialog> {
  bool _busy = false;
  bool _failed = false;

  Future<void> _confirm() async {
    if (_busy) {
      return;
    }
    setState(() {
      _busy = true;
      _failed = false;
    });

    final result = await ref
        .read(privacyControllerProvider.notifier)
        .deleteAccount();
    if (!mounted) {
      return;
    }
    if (result.status == PrivacyDeleteStatus.success) {
      Navigator.of(context).pop(DeleteAccountOutcome.deleted);
      return;
    }
    if (result.failure is UnauthorizedFailure) {
      Navigator.of(context).pop(DeleteAccountOutcome.sessionExpired);
      return;
    }
    setState(() {
      _busy = false;
      _failed = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return PopScope(
      canPop: !_busy,
      child: AlertDialog(
        scrollable: true,
        title: Text(l10n.privacyDialogTitle),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.privacyDialogLead,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space3),
            _Consequence(label: l10n.privacyRemoveAccount),
            _Consequence(label: l10n.privacyRemoveShadow),
            _Consequence(label: l10n.privacyRemoveMessages),
            _Consequence(label: l10n.privacyRemoveHistory),
            _Consequence(label: l10n.privacyRemoveConnections),
            _Consequence(label: l10n.privacyRemovePasskeys),
            SizedBox(height: spacing.space3),
            Text(
              l10n.privacyWithinThirtyDays,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space3),
            Text(
              l10n.privacyDialogSignout,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space2),
            Text(
              l10n.privacyDialogReports,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space3),
            Text(
              l10n.privacyDialogFinal,
              style: type.bodyLg.copyWith(color: colors.crimson700),
            ),
            if (_failed) ...[
              SizedBox(height: spacing.space4),
              UmbraInlineNotice(
                message: l10n.privacyDialogError,
                tone: UmbraNoticeTone.danger,
                liveRegion: true,
              ),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: _busy
                ? null
                : () =>
                      Navigator.of(context).pop(DeleteAccountOutcome.cancelled),
            child: Text(l10n.privacyDialogCancel),
          ),
          UmbraButton(
            label: l10n.privacyDialogConfirm,
            variant: UmbraButtonVariant.destructive,
            loading: _busy,
            onPressed: _busy ? null : _confirm,
          ),
        ],
      ),
    );
  }
}

class _Consequence extends StatelessWidget {
  const _Consequence({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space2),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.remove, size: sizing.iconSm, color: colors.textSecondary),
          SizedBox(width: spacing.space2),
          Expanded(
            child: Text(
              label,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
          ),
        ],
      ),
    );
  }
}
