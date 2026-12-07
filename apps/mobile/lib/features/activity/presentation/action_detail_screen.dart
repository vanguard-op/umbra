import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../home/data/home_models.dart';
import '../../home/presentation/home_format.dart';
import '../activity_routes.dart';
import '../controllers/action_detail_controller.dart';
import '../data/activity_models.dart';
import 'activity_format.dart';
import 'widgets/action_edited_badge.dart';
import 'widgets/action_status_badge.dart';

/// Screen 16: one action, the rule behind it, and whether it can be undone.
///
/// The result and the undo control own the screen; the policy and version
/// history read as supporting context beneath them. Every declared state is
/// composed here: loading, missing, error, undo confirming/submitting/success/
/// failure, Stripe authentication waiting/opened/failed, a declined or
/// abandoned purchase, a refunded purchase, and the non-refundable manual path
/// (FEAT-006, FEAT-008).
class ActionDetailScreen extends ConsumerStatefulWidget {
  const ActionDetailScreen({super.key, required this.actionId});

  final String actionId;

  @override
  ConsumerState<ActionDetailScreen> createState() => _ActionDetailScreenState();
}

class _ActionDetailScreenState extends ConsumerState<ActionDetailScreen>
    with WidgetsBindingObserver {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  /// A confirmed Stripe charge arrives while the owner is at the bank or back
  /// in the app, so a resume re-reads a purchase still waiting on
  /// authentication. Nothing is confirmed locally (Screen 16 Authenticating).
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) {
      return;
    }
    final provider = actionDetailControllerProvider(widget.actionId);
    final data = ref.read(provider).value;
    final record = data?.action;
    if (record == null) {
      return;
    }
    if (record.action.status == 'authenticating' ||
        (data?.authenticationOpened ?? false)) {
      ref.read(provider.notifier).checkStatus();
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final provider = actionDetailControllerProvider(widget.actionId);
    final async = ref.watch(provider);
    final router = GoRouter.maybeOf(context);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.actionDetailTitle,
        backTooltip: l10n.backLabel,
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const BackButtonIcon(),
          // A deep link can land here without the log beneath it; the back
          // action then opens the log instead of popping an empty stack.
          onPressed: () {
            if (router?.canPop() ?? false) {
              router!.pop();
            } else {
              context.go(ActivityRoutes.log);
            }
          },
        ),
      ),
      body: async.when(
        loading: () => _frame(context, const _DetailSkeleton()),
        error: (error, stack) => _frame(
          context,
          UmbraErrorState(
            headline: l10n.actionDetailLoadError,
            body: l10n.onboardingGenericError,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref.read(provider.notifier).retry(),
          ),
        ),
        data: (data) {
          if (data.notFound) {
            return _frame(
              context,
              UmbraEmptyState(
                icon: Icons.search_off,
                headline: l10n.actionDetailNotFound,
                body: l10n.actionDetailNotFoundBody,
                actionLabel: l10n.actionDetailOpenLog,
                onAction: () => _openLog(context),
              ),
            );
          }
          final record = data.action;
          if (data.failed || record == null) {
            return _frame(
              context,
              UmbraErrorState(
                headline: l10n.actionDetailLoadError,
                body: l10n.onboardingGenericError,
                retryLabel: l10n.retryLabel,
                onRetry: () => ref.read(provider.notifier).retry(),
              ),
            );
          }
          return _buildDetail(context, ref, data, record);
        },
      ),
    );
  }

  Widget _buildDetail(
    BuildContext context,
    WidgetRef ref,
    ActionDetailData data,
    ActivityAction record,
  ) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final provider = actionDetailControllerProvider(widget.actionId);
    final action = record.action;
    final canUndo = action.reversible && action.status == 'executed';
    final authenticating =
        action.category == 'purchase' && action.status == 'authenticating';
    final purchaseFailed =
        action.category == 'purchase' && action.status == 'failed';

    final children = <Widget>[
      _SummaryCard(record: record),
      if (authenticating) ...[
        SizedBox(height: spacing.space5),
        _AuthenticationSection(
          record: record,
          opening: data.openingAuthentication,
          opened: data.authenticationOpened,
          failed: data.authenticationFailed,
          expiresAt: data.authenticationExpiresAt,
          checkingStatus: data.checkingStatus,
          statusCheckFailed: data.statusCheckFailed,
          onContinue: () => ref.read(provider.notifier).openAuthentication(),
          onCheckStatus: () => ref.read(provider.notifier).checkStatus(),
        ),
      ],
      if (purchaseFailed) ...[
        SizedBox(height: spacing.space5),
        UmbraErrorState(
          headline: l10n.actionDetailPurchaseFailedHeadline,
          body: record.failureReason == null
              ? l10n.actionDetailPurchaseFailedBody
              : l10n.actionDetailPurchaseFailedNext,
        ),
      ],
      SizedBox(height: spacing.space5),
      _UndoSection(
        record: record,
        undoing: data.undoing,
        undoFailed: data.undoFailed,
        undoSucceeded: data.undoSucceeded,
        canUndo: canUndo,
        onUndo: () => _confirmUndo(context, ref, provider, record),
        onOpenThread: () => _openThread(context, action.threadId),
      ),
      SizedBox(height: spacing.space5),
      _PolicyCard(
        approvals: data.approvals,
        failed: data.approvalsFailed,
        onRetry: () => ref.read(provider.notifier).retry(),
      ),
      if (record.isEdited) ...[
        SizedBox(height: spacing.space5),
        _VersionHistoryCard(record: record),
      ],
    ];

    return _list(context, children);
  }

  Future<void> _confirmUndo(
    BuildContext context,
    WidgetRef ref,
    AsyncNotifierProvider<ActionDetailController, ActionDetailData> provider,
    ActivityAction record,
  ) async {
    final l10n = AppLocalizations.of(context);
    final confirmed = await UmbraDialog.show(
      context,
      title: actionReversalTitle(l10n, record),
      content: Text(actionUndoBody(l10n, record)),
      cancelLabel: l10n.actionDetailUndoCancel,
      confirmLabel: actionReversalConfirmLabel(l10n, record),
    );
    if (confirmed != true || !context.mounted) {
      return;
    }
    await ref.read(provider.notifier).undo();
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.record});

  final ActivityAction record;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final action = record.action;
    final at = action.executedAt;
    final parameters = record.parameters;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.actionDetailSummaryHeading,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space2),
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              ActionStatusBadge(status: action.status),
              if (record.isEdited) const ActionEditedBadge(isEdited: true),
              Text(
                actionCategoryLabel(l10n, action.category),
                style: type.label.copyWith(color: colors.textSecondary),
              ),
            ],
          ),
          SizedBox(height: spacing.space3),
          Text(
            action.description,
            style: type.heading1.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space4),
          _Fact(
            label: l10n.actionDetailService,
            value: actionServiceLabel(l10n, action.targetService),
          ),
          _Fact(
            label: l10n.actionDetailRisk,
            value: approvalRiskLabel(l10n, action.riskLevel),
          ),
          _Fact(
            label: action.category == 'purchase'
                ? l10n.actionDetailAmount
                : l10n.actionDetailCost,
            value: actionAmountLabel(l10n, record),
          ),
          if (action.externalReference != null &&
              action.externalReference!.isNotEmpty)
            _Fact(
              label: l10n.actionDetailReference,
              value: action.externalReference!,
              mono: true,
            ),
          _Fact(
            label: at == null
                ? l10n.actionDetailProposed
                : l10n.actionDetailCompleted,
            value: actionTimeLabel(l10n, at ?? action.createdAt),
          ),
          if (action.status == 'failed' && record.failureReason != null) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: record.failureReason!,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          if (parameters != null) ...[
            SizedBox(height: spacing.space3),
            Divider(height: spacing.space5, color: colors.border),
            SizedBox(height: spacing.space2),
            Text(
              l10n.actionDetailParametersHeading,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space2),
            ..._parameterRows(l10n, parameters),
          ],
        ],
      ),
    );
  }

  /// The category-specific plan fields Screen 16 shows under the result.
  List<Widget> _parameterRows(
    AppLocalizations l10n,
    ActionParameters parameters,
  ) {
    return switch (parameters) {
      MessagingParameters() => [
        _Fact(
          label: l10n.actionDetailParameterRecipient,
          value: parameters.recipient,
        ),
        _Fact(
          label: l10n.actionDetailParameterSubject,
          value: parameters.subject,
        ),
        _BlockFact(
          label: l10n.actionDetailParameterBody,
          value: parameters.body,
        ),
      ],
      SchedulingParameters() => [
        _Fact(label: l10n.actionDetailParameterTitle, value: parameters.title),
        _Fact(
          label: l10n.actionDetailParameterStarts,
          value: actionTimeLabel(l10n, parameters.startsAt),
        ),
        _Fact(
          label: l10n.actionDetailParameterEnds,
          value: actionTimeLabel(l10n, parameters.endsAt),
        ),
        _Fact(
          label: l10n.actionDetailParameterParticipants,
          value: parameters.participants.join(', '),
        ),
        if (parameters.location != null)
          _Fact(
            label: l10n.actionDetailParameterLocation,
            value: parameters.location!,
          ),
      ],
      PurchaseParameters() => [
        _Fact(
          label: l10n.actionDetailParameterMerchant,
          value: parameters.merchant,
        ),
        _Fact(
          label: l10n.actionDetailParameterCurrency,
          value: parameters.currency,
        ),
      ],
      DataShareParameters() => [
        _Fact(
          label: l10n.actionDetailParameterRecipient,
          value: parameters.recipient,
        ),
        _BlockFact(
          label: l10n.actionDetailParameterData,
          value: parameters.dataDescription,
        ),
        _Fact(
          label: l10n.actionDetailParameterPurpose,
          value: parameters.purpose,
        ),
      ],
    };
  }
}

/// The Stripe-hosted step a challenged purchase waits on (Screen 16
/// Authenticating). The charge is pending until Stripe reports success, so no
/// result is asserted here; the owner can continue the step or re-check it.
class _AuthenticationSection extends StatelessWidget {
  const _AuthenticationSection({
    required this.record,
    required this.opening,
    required this.opened,
    required this.failed,
    required this.expiresAt,
    required this.checkingStatus,
    required this.statusCheckFailed,
    required this.onContinue,
    required this.onCheckStatus,
  });

  final ActivityAction record;
  final bool opening;
  final bool opened;
  final bool failed;
  final DateTime? expiresAt;
  final bool checkingStatus;
  final bool statusCheckFailed;
  final VoidCallback onContinue;
  final VoidCallback onCheckStatus;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final merchant = actionMerchant(record);

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.actionDetailAuthHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space2),
          Text(
            l10n.actionDetailAuthBody,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space3),
          if (merchant != null)
            _Fact(label: l10n.actionDetailParameterMerchant, value: merchant),
          _Fact(
            label: l10n.actionDetailAuthPendingCharge,
            value: actionAmountLabel(l10n, record),
          ),
          if (expiresAt != null)
            _Fact(
              label: l10n.actionDetailAuthExpires,
              value: actionTimeLabel(l10n, expiresAt!),
            ),
          if (failed) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: l10n.actionDetailAuthFailed,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
          ],
          if (opened) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: l10n.actionDetailAuthOpened,
              tone: UmbraNoticeTone.info,
              liveRegion: true,
            ),
          ],
          if (statusCheckFailed) ...[
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: l10n.actionDetailAuthStatusFailed,
              tone: UmbraNoticeTone.warning,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          UmbraButton(
            label: l10n.actionDetailAuthContinue,
            icon: Icons.open_in_new,
            expand: true,
            loading: opening,
            onPressed: opening ? null : onContinue,
          ),
          if (opened || statusCheckFailed) ...[
            SizedBox(height: spacing.space2),
            UmbraButton(
              label: checkingStatus
                  ? l10n.actionDetailAuthChecking
                  : l10n.actionDetailAuthCheckStatus,
              variant: UmbraButtonVariant.secondary,
              expand: true,
              loading: checkingStatus,
              onPressed: checkingStatus ? null : onCheckStatus,
            ),
          ],
        ],
      ),
    );
  }
}

/// Both immutable plan snapshots after an owner edit (Screen 16 Version
/// history, FEAT-008).
class _VersionHistoryCard extends StatelessWidget {
  const _VersionHistoryCard({required this.record});

  final ActivityAction record;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.actionDetailVersionsHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.actionDetailVersionsBody,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          for (var index = 0; index < record.versions.length; index++) ...[
            if (index > 0)
              Divider(height: spacing.space6, color: colors.border),
            if (index == 0) SizedBox(height: spacing.space4),
            _VersionEntry(version: record.versions[index]),
          ],
        ],
      ),
    );
  }
}

class _VersionEntry extends StatelessWidget {
  const _VersionEntry({required this.version});

  final ActionVersion version;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final approved = version.source == 'approved';

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: spacing.space2,
          runSpacing: spacing.space1,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            UmbraBadge(
              label: actionVersionSourceLabel(l10n, version.source),
              tone: approved ? UmbraBadgeTone.success : UmbraBadgeTone.info,
            ),
            Text(
              l10n.actionDetailVersionRecorded(
                actionTimeLabel(l10n, version.createdAt),
              ),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ],
        ),
        SizedBox(height: spacing.space2),
        Text(
          version.description,
          style: type.bodyLg.copyWith(color: colors.textPrimary),
        ),
        SizedBox(height: spacing.space2),
        _Fact(
          label: l10n.actionDetailAmount,
          value: actionVersionAmountLabel(l10n, version),
        ),
        _Fact(
          label: l10n.actionDetailVersionPlan,
          value: actionParameterSummary(l10n, version.parameters),
        ),
      ],
    );
  }
}

class _PolicyCard extends StatelessWidget {
  const _PolicyCard({
    required this.approvals,
    required this.failed,
    required this.onRetry,
  });

  final List<ApprovalEntity> approvals;
  final bool failed;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final latest = latestApproval(approvals);

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.actionDetailPolicyHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space3),
          if (failed)
            UmbraErrorState(
              headline: l10n.actionDetailApprovalsError,
              body: l10n.onboardingGenericError,
              retryLabel: l10n.retryLabel,
              onRetry: onRetry,
            )
          else if (latest == null)
            Text(
              l10n.actionDetailNoApproval,
              style: type.body.copyWith(color: colors.textSecondary),
            )
          else ...[
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space2,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                UmbraBadge(
                  label: approvalStatusLabel(l10n, latest.status),
                  tone: approvalStatusTone(latest.status),
                ),
                Text(
                  latest.decidedAt == null
                      ? l10n.actionDetailWaiting
                      : l10n.actionDetailDecided(
                          actionTimeLabel(l10n, latest.decidedAt!),
                        ),
                  style: type.caption.copyWith(color: colors.textSecondary),
                ),
              ],
            ),
            if (latest.note != null && latest.note!.trim().isNotEmpty) ...[
              SizedBox(height: spacing.space3),
              Text(
                l10n.actionDetailNoteLabel,
                style: type.label.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: spacing.space1),
              Text(
                latest.note!,
                style: type.body.copyWith(color: colors.textPrimary),
              ),
            ],
            if (approvals.length > 1) ...[
              SizedBox(height: spacing.space4),
              Text(
                l10n.actionDetailApprovalHeading,
                style: type.label.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: spacing.space2),
              for (final approval in approvals)
                _ApprovalRow(approval: approval),
            ],
          ],
        ],
      ),
    );
  }
}

class _ApprovalRow extends StatelessWidget {
  const _ApprovalRow({required this.approval});

  final ApprovalEntity approval;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space2),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          UmbraBadge(
            label: approvalStatusLabel(l10n, approval.status),
            tone: approvalStatusTone(approval.status),
          ),
          SizedBox(width: spacing.space2),
          Expanded(
            child: Text(
              approval.decidedAt == null
                  ? l10n.actionDetailWaiting
                  : l10n.actionDetailDecided(
                      actionTimeLabel(l10n, approval.decidedAt!),
                    ),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
        ],
      ),
    );
  }
}

class _UndoSection extends StatelessWidget {
  const _UndoSection({
    required this.record,
    required this.undoing,
    required this.undoFailed,
    required this.undoSucceeded,
    required this.canUndo,
    required this.onUndo,
    required this.onOpenThread,
  });

  final ActivityAction record;
  final bool undoing;
  final bool undoFailed;
  final bool undoSucceeded;
  final bool canUndo;
  final VoidCallback onUndo;
  final VoidCallback onOpenThread;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final action = record.action;
    // A failed, denied, or cancelled action can never be reversed, so the
    // section keeps only the thread exit instead of showing a dead Undo
    // control (Screen 16 Failed).
    final terminal =
        action.status == 'failed' ||
        action.status == 'denied' ||
        action.status == 'cancelled';

    if (terminal) {
      return UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        padding: EdgeInsets.all(spacing.space5),
        child: UmbraButton(
          label: l10n.actionDetailOpenThread,
          icon: Icons.chat_bubble_outline,
          variant: UmbraButtonVariant.secondary,
          expand: true,
          onPressed: onOpenThread,
        ),
      );
    }

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            action.category == 'purchase'
                ? l10n.actionDetailRefundHeading
                : l10n.actionDetailUndoHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space3),
          if (undoSucceeded) ...[
            UmbraInlineNotice(
              message: actionReversalSucceededLabel(l10n, record),
              tone: UmbraNoticeTone.success,
              liveRegion: true,
            ),
            SizedBox(height: spacing.space3),
          ],
          if (undoFailed) ...[
            UmbraInlineNotice(
              message: actionReversalFailedLabel(l10n, record),
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
            SizedBox(height: spacing.space1),
            Text(
              actionUndoRecovery(l10n, record),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space3),
          ],
          if (canUndo) ...[
            Text(
              actionUndoBody(l10n, record),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space4),
            UmbraButton(
              label: undoing
                  ? actionReversalProgressLabel(l10n, record)
                  : actionReversalLabel(l10n, record),
              icon: action.category == 'purchase'
                  ? Icons.currency_exchange
                  : Icons.undo,
              expand: true,
              loading: undoing,
              onPressed: undoing ? null : onUndo,
            ),
          ] else if (action.status == 'undone')
            Text(
              actionAlreadyReversedLabel(l10n, record),
              style: type.body.copyWith(color: colors.textSecondary),
            )
          else if (!action.reversible) ...[
            Text(
              actionUnavailableLabel(l10n, record),
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space1),
            Text(
              actionManualPath(l10n, record),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ] else
            Text(
              l10n.actionDetailOnlyExecuted,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          SizedBox(height: spacing.space4),
          UmbraButton(
            label: l10n.actionDetailOpenThread,
            icon: Icons.chat_bubble_outline,
            variant: UmbraButtonVariant.secondary,
            expand: true,
            onPressed: onOpenThread,
          ),
        ],
      ),
    );
  }
}

class _Fact extends StatelessWidget {
  const _Fact({required this.label, required this.value, this.mono = false});

  final String label;
  final String value;
  final bool mono;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space2),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 2,
            child: Text(
              label,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          SizedBox(width: spacing.space3),
          Expanded(
            flex: 3,
            child: Text(
              value,
              style: mono
                  ? context.umbraMono.copyWith(color: colors.textPrimary)
                  : type.body.copyWith(color: colors.textPrimary),
            ),
          ),
        ],
      ),
    );
  }
}

/// A labelled multiline value such as a message body or shared data.
class _BlockFact extends StatelessWidget {
  const _BlockFact({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space2),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space1),
          Text(value, style: type.body.copyWith(color: colors.textPrimary)),
        ],
      ),
    );
  }
}

class _DetailSkeleton extends StatelessWidget {
  const _DetailSkeleton();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Semantics(
      container: true,
      label: l10n.actionDetailLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSurface(
              tone: UmbraSurfaceTone.secondary,
              padding: EdgeInsets.all(spacing.space5),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  UmbraSkeleton(
                    width: spacing.space8 * 2,
                    height: spacing.space3,
                  ),
                  SizedBox(height: spacing.space4),
                  UmbraSkeleton(height: spacing.space6),
                  SizedBox(height: spacing.space3),
                  FractionallySizedBox(
                    widthFactor: 0.8,
                    alignment: Alignment.centerLeft,
                    child: UmbraSkeleton(height: spacing.space4),
                  ),
                  SizedBox(height: spacing.space3),
                  FractionallySizedBox(
                    widthFactor: 0.6,
                    alignment: Alignment.centerLeft,
                    child: UmbraSkeleton(height: spacing.space3),
                  ),
                ],
              ),
            ),
            SizedBox(height: spacing.space5),
            UmbraSkeleton(
              height: spacing.space8 * 3,
              borderRadius: UmbraRadii.lg,
            ),
            SizedBox(height: spacing.space5),
            UmbraButton(
              label: l10n.actionDetailUndo,
              expand: true,
              onPressed: null,
            ),
          ],
        ),
      ),
    );
  }
}

Widget _frame(BuildContext context, Widget child) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: child,
        ),
      ),
    ],
  );
}

Widget _list(BuildContext context, List<Widget> children) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        ),
      ),
    ],
  );
}

void _openLog(BuildContext context) {
  GoRouter.maybeOf(context)?.go('/activity');
}

void _openThread(BuildContext context, String threadId) {
  GoRouter.maybeOf(context)?.push('/threads/${Uri.encodeComponent(threadId)}');
}

double _gutter(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile ||
    UmbraDeviceClass.phablet => context.umbraSpace.space4,
    _ => context.umbraSpace.space8,
  };
}

double _contentWidth(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile || UmbraDeviceClass.phablet => double.infinity,
    _ => context.umbraSpace.space8 * 12,
  };
}
