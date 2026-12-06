import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';

/// What the owner decided in the approval sheet.
enum ApprovalSheetOutcome { approved, edited, denied, queued, fresh }

/// The approval overlay (Screen 8 Approval bottom sheet).
///
/// Every decision records through the thread controller; the sheet keeps its
/// own submitting and validation state, and closes with the outcome the
/// screen turns into a live notice (FEAT-007).
class ApprovalSheet extends ConsumerStatefulWidget {
  const ApprovalSheet({
    super.key,
    required this.threadId,
    required this.item,
    required this.now,
  });

  final String threadId;
  final ThreadApprovalListItem item;
  final DateTime now;

  static Future<ApprovalSheetOutcome?> show(
    BuildContext context, {
    required String threadId,
    required ThreadApprovalListItem item,
    required DateTime now,
  }) {
    return showModalBottomSheet<ApprovalSheetOutcome>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (sheetContext) =>
          ApprovalSheet(threadId: threadId, item: item, now: now),
    );
  }

  @override
  ConsumerState<ApprovalSheet> createState() => _ApprovalSheetState();
}

class _ApprovalSheetState extends ConsumerState<ApprovalSheet> {
  late final TextEditingController _plan = TextEditingController(
    text: widget.item.action.description,
  );
  late final TextEditingController _amount = TextEditingController(
    text: (widget.item.action.costCents / 100).toStringAsFixed(2),
  );

  bool _editing = false;
  bool _submitting = false;
  String? _error;

  @override
  void dispose() {
    _plan.dispose();
    _amount.dispose();
    super.dispose();
  }

  bool get _expired => isApprovalExpired(widget.item.approval, widget.now);

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    if (_expired) {
      return UmbraSheet(
        title: l10n.threadApprovalExpiredTitle,
        subtitle: l10n.threadApprovalExpiredBody,
        actions: [
          UmbraButton(
            label: l10n.threadApprovalRequestFresh,
            onPressed: _submitting ? null : _requestFresh,
            variant: UmbraButtonVariant.secondary,
          ),
        ],
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: _details(context, l10n),
        ),
      );
    }

    return UmbraSheet(
      title: _editing ? l10n.threadApprovalEditTitle : l10n.threadApprovalTitle,
      subtitle: _editing
          ? l10n.threadApprovalEditIntro
          : l10n.threadApprovalBody,
      actions: _editing
          ? _editActions(context, l10n)
          : _readyActions(context, l10n),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (_editing)
            _editForm(context, l10n)
          else
            ..._details(context, l10n),
          if (_error != null) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: _error!,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
        ],
      ),
    );
  }

  List<Widget> _details(BuildContext context, AppLocalizations l10n) {
    final location = context.umbraSpace;
    final action = widget.item.action;
    return [
      _DetailRow(
        label: l10n.threadApprovalAction,
        value: actionCategoryLabel(l10n, action.category),
      ),
      SizedBox(height: location.space2),
      _DetailRow(
        label: l10n.threadApprovalCost,
        value: costLabel(l10n, action.costCents),
      ),
      SizedBox(height: location.space2),
      _DetailRow(
        label: l10n.threadApprovalRisk,
        value: approvalRiskLabel(l10n, action.riskLevel),
      ),
      SizedBox(height: location.space2),
      _DetailRow(
        label: l10n.threadApprovalExpires,
        value: relativeFuture(l10n, widget.item.approval.expiresAt, widget.now),
      ),
    ];
  }

  Widget _editForm(BuildContext context, AppLocalizations l10n) {
    final spacing = context.umbraSpace;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraField(
          controller: _plan,
          label: l10n.threadApprovalEditPlan,
          maxLines: 4,
          minLines: 2,
          maxLength: 500,
          enabled: !_submitting,
        ),
        SizedBox(height: spacing.space3),
        UmbraField(
          controller: _amount,
          label: l10n.threadApprovalEditAmount,
          hint: l10n.threadApprovalEditAmountHint,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          enabled: !_submitting,
        ),
      ],
    );
  }

  List<Widget> _readyActions(BuildContext context, AppLocalizations l10n) {
    return [
      UmbraButton(
        label: l10n.threadApprovalApprove,
        onPressed: _submitting ? null : () => _decide('approved'),
        loading: _submitting,
      ),
      UmbraButton(
        label: l10n.threadApprovalEdit,
        onPressed: _submitting ? null : _startEdit,
        variant: UmbraButtonVariant.secondary,
      ),
      UmbraButton(
        label: l10n.threadApprovalDeny,
        onPressed: _submitting ? null : () => _decide('denied'),
        variant: UmbraButtonVariant.ghost,
      ),
    ];
  }

  List<Widget> _editActions(BuildContext context, AppLocalizations l10n) {
    return [
      UmbraButton(
        label: l10n.threadApprovalEditApprove,
        onPressed: _submitting ? null : _approveEdit,
        loading: _submitting,
      ),
      UmbraButton(
        label: l10n.threadApprovalEditCancel,
        onPressed: _submitting ? null : _cancelEdit,
        variant: UmbraButtonVariant.ghost,
      ),
    ];
  }

  void _startEdit() {
    setState(() {
      _editing = true;
      _error = null;
    });
  }

  void _cancelEdit() {
    setState(() {
      _editing = false;
      _error = null;
      _plan.text = widget.item.action.description;
      _amount.text = (widget.item.action.costCents / 100).toStringAsFixed(2);
    });
  }

  Future<void> _decide(String status) async {
    final l10n = AppLocalizations.of(context);
    setState(() {
      _submitting = true;
      _error = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .decideApproval(approvalId: widget.item.approval.id, status: status);
    _finish(
      result: result,
      success: status == 'approved'
          ? ApprovalSheetOutcome.approved
          : ApprovalSheetOutcome.denied,
      l10n: l10n,
    );
  }

  Future<void> _approveEdit() async {
    final l10n = AppLocalizations.of(context);
    final plan = _plan.text.trim();
    final amount = double.tryParse(_amount.text.trim().replaceAll(',', '.'));
    final originalCents = widget.item.action.costCents;
    final nextCents = amount == null ? null : (amount * 100).round();

    String? validation;
    if (plan.isEmpty) {
      validation = l10n.threadApprovalEditPlanEmpty;
    } else if (plan.length > 500) {
      validation = l10n.threadApprovalEditPlanTooLong;
    } else if (nextCents == null || nextCents < 0) {
      validation = l10n.threadApprovalEditAmountInvalid;
    } else if (plan == widget.item.action.description &&
        nextCents == originalCents) {
      validation = l10n.threadApprovalEditNoChange;
    }
    if (validation != null) {
      setState(() => _error = validation);
      return;
    }

    setState(() {
      _submitting = true;
      _error = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .decideApproval(
          approvalId: widget.item.approval.id,
          status: 'approved',
          edits: ApprovalActionEdits(description: plan, costCents: nextCents),
        );
    _finish(result: result, success: ApprovalSheetOutcome.edited, l10n: l10n);
  }

  Future<void> _requestFresh() async {
    final l10n = AppLocalizations.of(context);
    setState(() {
      _submitting = true;
      _error = null;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendMessage(l10n.threadApprovalFreshMessage);
    _finish(result: result, success: ApprovalSheetOutcome.fresh, l10n: l10n);
  }

  void _finish({
    required ThreadActionResult<Object?> result,
    required ApprovalSheetOutcome success,
    required AppLocalizations l10n,
  }) {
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
    Navigator.of(context)
        .pop(result.isQueued ? ApprovalSheetOutcome.queued : success);
  }
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final type = context.umbraType;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: context.umbraSpace.space8,
          child: Text(
            label,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: type.body.copyWith(color: colors.textPrimary),
          ),
        ),
      ],
    );
  }
}
