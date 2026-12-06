import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';
import '../thread_format.dart';

/// The report overlay (Screen 8 Report dialog; FEAT-010).
///
/// A report is confirmed only after the controller accepts it; while offline
/// the confirmation says it is queued.
class ThreadReportDialog extends ConsumerStatefulWidget {
  const ThreadReportDialog({super.key, required this.threadId});

  final String threadId;

  static Future<void> show(BuildContext context, {required String threadId}) {
    return showDialog<void>(
      context: context,
      builder: (dialogContext) => ThreadReportDialog(threadId: threadId),
    );
  }

  @override
  ConsumerState<ThreadReportDialog> createState() => _ThreadReportDialogState();
}

class _ThreadReportDialogState extends ConsumerState<ThreadReportDialog> {
  final TextEditingController _detail = TextEditingController();
  String? _category;
  bool _submitting = false;
  bool _submitted = false;
  bool _queued = false;
  String? _validation;
  String? _error;

  @override
  void dispose() {
    _detail.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (_submitted) {
      return AlertDialog(
        title: Text(l10n.threadReportReceived),
        content: Text(
          _queued ? l10n.threadReportQueued : l10n.threadReportReceivedBody,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(l10n.threadReportClose),
          ),
        ],
      );
    }

    return AlertDialog(
      title: Text(l10n.threadReportTitle),
      scrollable: true,
      content: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(l10n.threadReportIntro),
          SizedBox(height: spacing.space4),
          DropdownButtonFormField<String>(
            initialValue: _category,
            isExpanded: true,
            decoration: InputDecoration(
              labelText: l10n.threadReportCategoryLabel,
            ),
            items: [
              for (final option in _reportCategories(l10n))
                DropdownMenuItem(
                  value: option.value,
                  child: Text(option.label),
                ),
            ],
            onChanged: _submitting
                ? null
                : (value) => setState(() => _category = value),
          ),
          SizedBox(height: spacing.space3),
          UmbraField(
            controller: _detail,
            label: l10n.threadReportDetailLabel,
            hint: l10n.threadReportDetailHint,
            maxLines: 4,
            minLines: 3,
            enabled: !_submitting,
          ),
          if (_validation != null) ...[
            SizedBox(height: spacing.space2),
            Text(
              _validation!,
              style: context.umbraType.caption.copyWith(
                color: context.umbraColors.crimson700,
              ),
            ),
          ],
          if (_error != null) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: _error!,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: _submitting ? null : () => Navigator.of(context).pop(),
          child: Text(l10n.threadReportCancel),
        ),
        TextButton(
          onPressed: _submitting ? null : _submit,
          child: Text(
            _submitting ? l10n.threadComposerSending : l10n.threadReportSubmit,
          ),
        ),
      ],
    );
  }

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final detail = _detail.text.trim();
    if (_category == null || detail.isEmpty) {
      setState(() {
        _validation = l10n.threadReportValidation;
        _error = null;
      });
      return;
    }
    setState(() {
      _submitting = true;
      _validation = null;
      _error = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .submitReport(category: _category!, detail: detail);
    if (!mounted) {
      return;
    }
    if (result.failure != null) {
      setState(() {
        _submitting = false;
        _error = failureMessage(l10n, result.failure!);
      });
      return;
    }
    setState(() {
      _submitting = false;
      _submitted = true;
      _queued = result.isQueued;
    });
  }

  List<({String value, String label})> _reportCategories(
    AppLocalizations l10n,
  ) {
    return [
      (value: 'harassment', label: l10n.threadReportHarassment),
      (value: 'impersonation', label: l10n.threadReportImpersonation),
      (value: 'sexual', label: l10n.threadReportSexual),
      (value: 'self_harm', label: l10n.threadReportSelfHarm),
      (value: 'spam', label: l10n.threadReportSpam),
      (value: 'privacy', label: l10n.threadReportPrivacy),
    ];
  }
}
