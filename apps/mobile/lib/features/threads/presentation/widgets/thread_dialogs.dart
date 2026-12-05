import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import '../thread_format.dart';
import 'thread_notices.dart';

enum _ReportStage { editing, submitting, submitted, queued }

/// Report dialog for Screen 8 (FEAT-010). Validates locally, blocks a second
/// submission, and confirms only after the server accepts; offline it says the
/// report is queued rather than claiming receipt.
class ThreadReportDialog extends StatefulWidget {
  const ThreadReportDialog({super.key, required this.onSubmit});

  final Future<ThreadActionResult<ThreadReportEntity>> Function({
    required String category,
    required String detail,
  })
  onSubmit;

  @override
  State<ThreadReportDialog> createState() => _ThreadReportDialogState();
}

class _ThreadReportDialogState extends State<ThreadReportDialog> {
  static const _categories = [
    'harassment',
    'impersonation',
    'sexual',
    'self_harm',
    'spam',
    'privacy',
  ];

  final _detail = TextEditingController();
  String _category = 'harassment';
  _ReportStage _stage = _ReportStage.editing;
  String? _validation;
  ApiFailure? _failure;

  @override
  void initState() {
    super.initState();
    // The submit control stays disabled until there is detail to send.
    _detail.addListener(_onDetailChanged);
  }

  void _onDetailChanged() {
    if (mounted) {
      setState(() {});
    }
  }

  @override
  void dispose() {
    _detail.removeListener(_onDetailChanged);
    _detail.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final detail = _detail.text.trim();
    if (detail.isEmpty) {
      setState(() => _validation = l10n.threadReportValidation);
      return;
    }
    if (detail.length > 2000) {
      setState(() => _validation = l10n.threadActionValidation);
      return;
    }
    setState(() {
      _validation = null;
      _failure = null;
      _stage = _ReportStage.submitting;
    });
    final result = await widget.onSubmit(category: _category, detail: detail);
    if (!mounted) {
      return;
    }
    setState(() {
      if (result.isSuccess) {
        _stage = _ReportStage.submitted;
      } else if (result.isQueued) {
        _stage = _ReportStage.queued;
      } else {
        _stage = _ReportStage.editing;
        _failure = result.failure;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final busy = _stage == _ReportStage.submitting;
    final finished =
        _stage == _ReportStage.submitted || _stage == _ReportStage.queued;

    return AlertDialog(
      title: Text(l10n.threadReportTitle),
      scrollable: true,
      content: finished
          ? Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                ThreadNoticeCard(
                  title: _stage == _ReportStage.submitted
                      ? l10n.threadReportReceived
                      : l10n.threadReportQueued,
                  body: _stage == _ReportStage.submitted
                      ? l10n.threadReportReceivedBody
                      : l10n.threadQueuedBody,
                  tone: _stage == _ReportStage.submitted
                      ? ThreadNoticeTone.success
                      : ThreadNoticeTone.warning,
                ),
              ],
            )
          : Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.threadReportIntro,
                  style: tokens.typography.body.copyWith(
                    color: colors.textSecondary,
                  ),
                ),
                SizedBox(height: space.space4),
                DropdownButtonFormField<String>(
                  initialValue: _category,
                  isExpanded: true,
                  decoration: InputDecoration(
                    labelText: l10n.threadReportCategoryLabel,
                  ),
                  items: [
                    for (final category in _categories)
                      DropdownMenuItem(
                        value: category,
                        child: Text(threadReportCategoryLabel(l10n, category)),
                      ),
                  ],
                  onChanged: busy
                      ? null
                      : (value) {
                          if (value != null) {
                            setState(() => _category = value);
                          }
                        },
                ),
                SizedBox(height: space.space3),
                TextField(
                  controller: _detail,
                  enabled: !busy,
                  maxLength: 2000,
                  minLines: 3,
                  maxLines: 5,
                  decoration: InputDecoration(
                    labelText: l10n.threadReportDetailLabel,
                    hintText: l10n.threadReportDetailPlaceholder,
                    helperText: l10n.threadReportDetailHint,
                    helperMaxLines: 2,
                    errorText: _validation,
                  ),
                ),
                if (_failure != null) ...[
                  SizedBox(height: space.space3),
                  ThreadNoticeCard(
                    title: l10n.threadActionGeneric,
                    body: threadFailureMessage(l10n, _failure!),
                    tone: ThreadNoticeTone.danger,
                  ),
                ],
              ],
            ),
      actions: finished
          ? [
              TextButton(
                onPressed: () => Navigator.of(context).pop(),
                child: Text(l10n.threadReportClose),
              ),
            ]
          : [
              TextButton(
                onPressed: busy ? null : () => Navigator.of(context).pop(),
                child: Text(l10n.threadReportCancel),
              ),
              FilledButton(
                onPressed: busy || _detail.text.trim().isEmpty ? null : _submit,
                child: busy
                    ? SizedBox(
                        width: tokens.sizing.iconSm,
                        height: tokens.sizing.iconSm,
                        child: const CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(l10n.threadReportSubmit),
              ),
            ],
    );
  }
}

/// Withdraw-consent dialog for Screen 8 (FEAT-010). The write runs only on
/// confirm; a queued result is reported by the caller.
class ThreadWithdrawDialog extends StatefulWidget {
  const ThreadWithdrawDialog({super.key, required this.onConfirm});

  final Future<ThreadActionResult<ThreadFriendship>> Function() onConfirm;

  @override
  State<ThreadWithdrawDialog> createState() => _ThreadWithdrawDialogState();
}

class _ThreadWithdrawDialogState extends State<ThreadWithdrawDialog> {
  bool _busy = false;
  ApiFailure? _failure;

  Future<void> _confirm() async {
    setState(() {
      _busy = true;
      _failure = null;
    });
    final result = await widget.onConfirm();
    if (!mounted) {
      return;
    }
    if (result.isSuccess || result.isQueued) {
      Navigator.of(context).pop(result);
      return;
    }
    setState(() {
      _busy = false;
      _failure = result.failure;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    return AlertDialog(
      title: Text(l10n.threadWithdrawTitle),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.threadWithdrawBody),
          if (_failure != null) ...[
            SizedBox(height: space.space3),
            ThreadNoticeCard(
              title: l10n.threadActionGeneric,
              body: threadFailureMessage(l10n, _failure!),
              tone: ThreadNoticeTone.danger,
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(),
          child: Text(l10n.threadWithdrawCancel),
        ),
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: tokens.colors.crimson700,
          ),
          onPressed: _busy ? null : _confirm,
          child: _busy
              ? SizedBox(
                  width: tokens.sizing.iconSm,
                  height: tokens.sizing.iconSm,
                  child: const CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.threadWithdrawConfirm),
        ),
      ],
    );
  }
}

/// Takeover dialog for Screen 8 (FEAT-004). The shadow stops sending only
/// after the owner confirms.
class ThreadTakeoverDialog extends StatefulWidget {
  const ThreadTakeoverDialog({super.key, required this.onConfirm});

  final Future<ThreadActionResult<ThreadDetailEntity>> Function() onConfirm;

  @override
  State<ThreadTakeoverDialog> createState() => _ThreadTakeoverDialogState();
}

class _ThreadTakeoverDialogState extends State<ThreadTakeoverDialog> {
  bool _busy = false;
  ApiFailure? _failure;

  Future<void> _confirm() async {
    setState(() {
      _busy = true;
      _failure = null;
    });
    final result = await widget.onConfirm();
    if (!mounted) {
      return;
    }
    if (result.isSuccess) {
      Navigator.of(context).pop(result);
      return;
    }
    setState(() {
      _busy = false;
      _failure = result.failure;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    return AlertDialog(
      title: Text(l10n.threadTakeoverTitle),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(l10n.threadTakeoverBody),
          if (_failure != null) ...[
            SizedBox(height: space.space3),
            ThreadNoticeCard(
              title: l10n.threadActionGeneric,
              body: threadFailureMessage(l10n, _failure!),
              tone: ThreadNoticeTone.danger,
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.of(context).pop(),
          child: Text(l10n.threadTakeoverCancel),
        ),
        FilledButton(
          onPressed: _busy ? null : _confirm,
          child: _busy
              ? SizedBox(
                  width: tokens.sizing.iconSm,
                  height: tokens.sizing.iconSm,
                  child: const CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.threadTakeoverConfirm),
        ),
      ],
    );
  }
}
