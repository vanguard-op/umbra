import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/api/api_failure.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../thread_format.dart';
import 'thread_notices.dart';

/// The approval sheet for Screen 8 (FEAT-007; C-001 listApprovals and
/// decideApproval).
///
/// Shows the proposed action, its risk, cost, and expiry, and asks for one of
/// the three declared decisions: approve, edit, or deny. A request past its
/// expiry is shown as expired and cannot be decided. The Action Detail and
/// Action Log exits stay disabled until FEAT-008.
class ThreadApprovalSheet extends StatefulWidget {
  const ThreadApprovalSheet({
    super.key,
    required this.data,
    required this.now,
    required this.onDecide,
    required this.onRequestFresh,
  });

  final ThreadData data;
  final DateTime now;
  final Future<ThreadActionResult<ThreadApprovalDecision>> Function({
    required String status,
    ApprovalActionEdits? edits,
  })
  onDecide;
  final VoidCallback onRequestFresh;

  @override
  State<ThreadApprovalSheet> createState() => _ThreadApprovalSheetState();
}

class _ThreadApprovalSheetState extends State<ThreadApprovalSheet> {
  late final TextEditingController _plan;
  late final TextEditingController _amount;
  bool _editing = false;
  bool _busy = false;
  bool _expiredByServer = false;
  String? _editError;
  ApiFailure? _failure;

  @override
  void initState() {
    super.initState();
    final action = widget.data.approval?.action;
    _plan = TextEditingController(text: action?.description ?? '');
    _amount = TextEditingController(text: _amountValue(action?.costCents ?? 0));
  }

  @override
  void didUpdateWidget(covariant ThreadApprovalSheet oldWidget) {
    super.didUpdateWidget(oldWidget);
    final action = widget.data.approval?.action;
    if (action != null && oldWidget.data.approval?.action.id != action.id) {
      _plan.text = action.description;
      _amount.text = _amountValue(action.costCents);
      _editing = false;
      _editError = null;
      _failure = null;
    }
  }

  @override
  void dispose() {
    _plan.dispose();
    _amount.dispose();
    super.dispose();
  }

  String _amountValue(int costCents) => (costCents / 100).toStringAsFixed(2);

  Future<void> _decide(String status, {ApprovalActionEdits? edits}) async {
    if (_busy) {
      return;
    }
    setState(() {
      _busy = true;
      _failure = null;
    });
    final result = await widget.onDecide(status: status, edits: edits);
    if (!mounted) {
      return;
    }
    setState(() {
      _busy = false;
      _failure = result.failure;
      if (result.isSuccess) {
        _editing = false;
      } else if (result.failure is ConflictFailure) {
        // The server expires a request its clock considers past `expiresAt`.
        _expiredByServer = true;
        _editing = false;
      }
    });
  }

  void _submitEdit() {
    final l10n = AppLocalizations.of(context);
    final action = widget.data.approval?.action;
    if (action == null) {
      return;
    }
    final description = _plan.text.trim();
    if (description.isEmpty) {
      setState(() => _editError = l10n.threadApprovalEditPlanEmpty);
      return;
    }
    if (description.length > 500) {
      setState(() => _editError = l10n.threadApprovalEditPlanTooLong);
      return;
    }
    final rawAmount = _amount.text.trim();
    final amount = double.tryParse(rawAmount);
    if (rawAmount.isEmpty || amount == null || amount < 0) {
      setState(() => _editError = l10n.threadApprovalEditAmountInvalid);
      return;
    }
    final costCents = (amount * 100).round();
    final edits = ApprovalActionEdits(
      description: description == action.description ? null : description,
      costCents: costCents == action.costCents ? null : costCents,
    );
    if (edits.description == null && edits.costCents == null) {
      setState(() => _editError = l10n.threadApprovalEditNoChange);
      return;
    }
    setState(() => _editError = null);
    _decide('approved', edits: edits);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final approval = widget.data.approval;
    if (approval == null) {
      return const SizedBox.shrink();
    }
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;
    final handleGap = space.space3;
    final railInset = space.space3;
    final type = tokens.typography;
    final action = approval.action;
    final expired =
        _expiredByServer || isApprovalExpired(approval.approval, widget.now);
    final decided = widget.data.decision;
    final approved = approval.approval.status == 'approved';
    final denied = approval.approval.status == 'denied';
    final cost = formatThreadCost(action.costCents, l10n.localeName);

    return Semantics(
      container: true,
      label: l10n.threadApprovalRegion,
      child: Container(
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.surfaceSecondary,
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
          border: Border.all(color: colors.border),
          boxShadow: [...tokens.shadows.shadow3],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Center(
              child: Container(
                width: space.space8,
                height: space.space1,
                margin: EdgeInsets.only(bottom: handleGap),
                decoration: BoxDecoration(
                  color: colors.ink300,
                  borderRadius: BorderRadius.circular(UmbraRadii.full),
                ),
              ),
            ),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        threadActionCategoryLabel(l10n, action.category),
                        style: type.caption.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                      SizedBox(height: space.space1),
                      Semantics(
                        header: true,
                        child: Text(
                          l10n.threadApprovalTitle,
                          style: type.heading2.copyWith(
                            color: colors.textPrimary,
                          ),
                        ),
                      ),
                      SizedBox(height: space.space1),
                      Text(
                        l10n.threadApprovalBody,
                        style: type.body.copyWith(color: colors.textSecondary),
                      ),
                    ],
                  ),
                ),
                SizedBox(width: space.space3),
                UmbraStatusBadge(
                  label: threadRiskLabel(l10n, action.riskLevel),
                  tone: switch (action.riskLevel) {
                    'low' => UmbraBadgeTone.success,
                    'high' => UmbraBadgeTone.danger,
                    _ => UmbraBadgeTone.warning,
                  },
                ),
              ],
            ),
            SizedBox(height: space.space4),
            Container(
              width: double.infinity,
              padding: EdgeInsets.only(left: railInset),
              decoration: BoxDecoration(
                border: Border(
                  left: BorderSide(color: colors.dusk300, width: 2),
                ),
              ),
              child: Text(
                action.description,
                style: type.bodyLg.copyWith(color: colors.textPrimary),
              ),
            ),
            SizedBox(height: space.space4),
            Wrap(
              spacing: space.space5,
              runSpacing: space.space3,
              children: [
                _Fact(
                  label: l10n.threadApprovalCost,
                  value: cost.isEmpty ? l10n.threadApprovalNoCost : cost,
                ),
                _Fact(
                  label: l10n.threadApprovalExpires,
                  value: formatThreadDateTime(
                    context,
                    approval.approval.expiresAt,
                  ),
                ),
                _Fact(
                  label: l10n.threadApprovalRisk,
                  value: threadRiskLabel(l10n, action.riskLevel),
                ),
              ],
            ),
            if (_failure != null) ...[
              SizedBox(height: space.space4),
              ThreadNoticeCard(
                title: l10n.threadActionGeneric,
                body: threadFailureMessage(l10n, _failure!),
                tone: ThreadNoticeTone.danger,
              ),
            ],
            if (widget.data.approvalQueued) ...[
              SizedBox(height: space.space4),
              ThreadNoticeCard(
                title: l10n.threadApprovalQueued,
                tone: ThreadNoticeTone.warning,
              ),
            ],
            if (decided != null || approved || denied) ...[
              SizedBox(height: space.space4),
              _DecisionResult(
                decision: decided,
                approved: approved,
                denied: denied,
                locale: l10n.localeName,
              ),
            ] else if (expired) ...[
              SizedBox(height: space.space4),
              ThreadNoticeCard(
                title: l10n.threadApprovalExpiredTitle,
                body: l10n.threadApprovalExpiredBody,
                tone: ThreadNoticeTone.warning,
              ),
              SizedBox(height: space.space3),
              OutlinedButton(
                onPressed: widget.onRequestFresh,
                child: Text(l10n.threadApprovalRequestFresh),
              ),
            ] else if (_editing) ...[
              SizedBox(height: space.space4),
              _EditForm(
                plan: _plan,
                amount: _amount,
                error: _editError,
                busy: _busy,
                onSubmit: _submitEdit,
                onCancel: () {
                  setState(() {
                    _editing = false;
                    _editError = null;
                    _plan.text = action.description;
                    _amount.text = _amountValue(action.costCents);
                  });
                },
              ),
            ] else ...[
              SizedBox(height: space.space4),
              Wrap(
                spacing: space.space2,
                runSpacing: space.space2,
                children: [
                  FilledButton(
                    onPressed: _busy ? null : () => _decide('approved'),
                    child: _busy
                        ? const _ButtonProgress()
                        : Text(l10n.threadApprovalApprove),
                  ),
                  FilledButton.tonal(
                    onPressed: _busy
                        ? null
                        : () => setState(() => _editing = true),
                    child: Text(l10n.threadApprovalEdit),
                  ),
                  OutlinedButton(
                    onPressed: _busy ? null : () => _decide('denied'),
                    child: Text(l10n.threadApprovalDeny),
                  ),
                ],
              ),
            ],
            SizedBox(height: space.space3),
            Divider(color: colors.border, height: 1),
            SizedBox(height: space.space1),
            Wrap(
              spacing: space.space1,
              children: [
                Tooltip(
                  message: l10n.threadApprovalUnavailable,
                  child: TextButton(
                    onPressed: null,
                    child: Text(l10n.threadApprovalViewDetail),
                  ),
                ),
                Tooltip(
                  message: l10n.threadApprovalUnavailable,
                  child: TextButton(
                    onPressed: null,
                    child: Text(l10n.threadApprovalViewLog),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Fact extends StatelessWidget {
  const _Fact({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: type.caption.copyWith(color: colors.textSecondary)),
        SizedBox(height: space.space1),
        Text(
          value,
          style: type.label.copyWith(
            color: colors.textPrimary,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}

class _DecisionResult extends StatelessWidget {
  const _DecisionResult({
    required this.decision,
    required this.approved,
    required this.denied,
    required this.locale,
  });

  final ThreadApprovalDecision? decision;
  final bool approved;
  final bool denied;
  final String locale;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;
    final previous = decision?.previousAction;
    final action = decision?.action;

    if (denied) {
      return ThreadNoticeCard(
        title: l10n.threadApprovalDenied,
        tone: ThreadNoticeTone.warning,
      );
    }
    if (previous == null || action == null) {
      return ThreadNoticeCard(
        title: l10n.threadApprovalApproved,
        tone: ThreadNoticeTone.success,
      );
    }
    final planChanged = previous.description != action.description;
    final amountChanged = previous.costCents != action.costCents;
    return ThreadNoticeCard(
      title: l10n.threadApprovalEdited,
      tone: ThreadNoticeTone.success,
      action: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (planChanged) ...[
            Text(
              l10n.threadApprovalUpdatedPlan,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            Text(
              action.description,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: space.space2),
            Text(
              l10n.threadApprovalPreviousPlan,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            Text(
              previous.description,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
          ],
          if (amountChanged) ...[
            SizedBox(height: space.space2),
            Text(
              l10n.threadApprovalUpdatedAmount,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            Text(
              formatThreadCost(action.costCents, locale),
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: space.space2),
            Text(
              l10n.threadApprovalPreviousAmount,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            Text(
              formatThreadCost(previous.costCents, locale),
              style: type.body.copyWith(color: colors.textPrimary),
            ),
          ],
        ],
      ),
    );
  }
}

class _EditForm extends StatelessWidget {
  const _EditForm({
    required this.plan,
    required this.amount,
    required this.error,
    required this.busy,
    required this.onSubmit,
    required this.onCancel,
  });

  final TextEditingController plan;
  final TextEditingController amount;
  final String? error;
  final bool busy;
  final VoidCallback onSubmit;
  final VoidCallback onCancel;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.threadApprovalEditTitle,
            style: tokens.typography.heading2.copyWith(
              color: tokens.colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space1),
        Text(
          l10n.threadApprovalEditIntro,
          style: tokens.typography.body.copyWith(
            color: tokens.colors.textSecondary,
          ),
        ),
        SizedBox(height: space.space3),
        TextField(
          controller: plan,
          maxLength: 500,
          maxLines: 3,
          minLines: 2,
          enabled: !busy,
          decoration: InputDecoration(
            labelText: l10n.threadApprovalEditPlan,
            errorText:
                error == l10n.threadApprovalEditPlanEmpty ||
                    error == l10n.threadApprovalEditPlanTooLong
                ? error
                : null,
          ),
        ),
        SizedBox(height: space.space2),
        TextField(
          controller: amount,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          enabled: !busy,
          decoration: InputDecoration(
            labelText: l10n.threadApprovalEditAmount,
            helperText: l10n.threadApprovalEditAmountHint,
            errorText: error == l10n.threadApprovalEditAmountInvalid
                ? error
                : null,
          ),
        ),
        if (error == l10n.threadApprovalEditNoChange) ...[
          SizedBox(height: space.space1),
          Text(
            error!,
            style: tokens.typography.caption.copyWith(
              color: tokens.colors.crimson700,
            ),
          ),
        ],
        SizedBox(height: space.space3),
        Wrap(
          spacing: space.space2,
          runSpacing: space.space2,
          children: [
            FilledButton(
              onPressed: busy ? null : onSubmit,
              child: busy
                  ? const _ButtonProgress()
                  : Text(l10n.threadApprovalEditApprove),
            ),
            OutlinedButton(
              onPressed: busy ? null : onCancel,
              child: Text(l10n.threadApprovalEditCancel),
            ),
          ],
        ),
      ],
    );
  }
}

class _ButtonProgress extends StatelessWidget {
  const _ButtonProgress();

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: context.umbraSize.iconSm,
      height: context.umbraSize.iconSm,
      child: const CircularProgressIndicator(strokeWidth: 2),
    );
  }
}
