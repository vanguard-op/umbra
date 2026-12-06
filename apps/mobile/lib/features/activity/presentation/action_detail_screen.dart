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
import 'activity_format.dart';
import 'widgets/action_status_badge.dart';

/// Screen 16: one action, the rule behind it, and whether it can be undone.
///
/// The result and the undo control own the screen; the policy and approval
/// history read as supporting context beneath them. Every declared state is
/// composed here: loading, missing, error, undo confirming/submitting/success/
/// failure, and the non-reversible explanation (FEAT-006, FEAT-008).
class ActionDetailScreen extends ConsumerWidget {
  const ActionDetailScreen({super.key, required this.actionId});

  final String actionId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final provider = actionDetailControllerProvider(actionId);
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
          final action = data.action;
          if (data.failed || action == null) {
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
          return _buildDetail(context, ref, data, action);
        },
      ),
    );
  }

  Widget _buildDetail(
    BuildContext context,
    WidgetRef ref,
    ActionDetailData data,
    ActionEntity action,
  ) {
    final spacing = context.umbraSpace;
    final provider = actionDetailControllerProvider(actionId);
    final canUndo = action.reversible && action.status == 'executed';

    final children = <Widget>[
      _SummaryCard(action: action),
      SizedBox(height: spacing.space5),
      _UndoSection(
        action: action,
        undoing: data.undoing,
        undoFailed: data.undoFailed,
        undoSucceeded: data.undoSucceeded,
        canUndo: canUndo,
        onUndo: () => _confirmUndo(context, ref, provider, action),
        onOpenThread: () => _openThread(context, action.threadId),
      ),
      SizedBox(height: spacing.space5),
      _PolicyCard(
        approvals: data.approvals,
        failed: data.approvalsFailed,
        onRetry: () => ref.read(provider.notifier).retry(),
      ),
    ];

    return _list(context, children);
  }

  Future<void> _confirmUndo(
    BuildContext context,
    WidgetRef ref,
    AsyncNotifierProvider<ActionDetailController, ActionDetailData> provider,
    ActionEntity action,
  ) async {
    final l10n = AppLocalizations.of(context);
    final confirmed = await UmbraDialog.show(
      context,
      title: l10n.actionDetailUndoTitle,
      content: Text(actionUndoBody(l10n, action)),
      cancelLabel: l10n.actionDetailUndoCancel,
      confirmLabel: l10n.actionDetailUndoConfirm,
    );
    if (confirmed != true || !context.mounted) {
      return;
    }
    await ref.read(provider.notifier).undo();
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.action});

  final ActionEntity action;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final at = action.executedAt;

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
            label: l10n.actionDetailCost,
            value: costLabel(l10n, action.costCents),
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
        ],
      ),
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
              for (final approval in approvals) _ApprovalRow(approval: approval),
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
    required this.action,
    required this.undoing,
    required this.undoFailed,
    required this.undoSucceeded,
    required this.canUndo,
    required this.onUndo,
    required this.onOpenThread,
  });

  final ActionEntity action;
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

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.actionDetailUndoHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space3),
          if (undoSucceeded) ...[
            UmbraInlineNotice(
              message: l10n.actionDetailUndoSucceeded,
              tone: UmbraNoticeTone.success,
              liveRegion: true,
            ),
            SizedBox(height: spacing.space3),
          ],
          if (undoFailed) ...[
            UmbraInlineNotice(
              message: l10n.actionDetailUndoFailed,
              tone: UmbraNoticeTone.danger,
              liveRegion: true,
            ),
            SizedBox(height: spacing.space1),
            Text(
              actionUndoRecovery(l10n, action),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space3),
          ],
          if (canUndo) ...[
            Text(
              actionUndoBody(l10n, action),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space4),
            UmbraButton(
              label: undoing ? l10n.actionDetailUndoing : l10n.actionDetailUndo,
              icon: Icons.undo,
              expand: true,
              loading: undoing,
              onPressed: undoing ? null : onUndo,
            ),
          ] else if (action.status == 'undone')
            Text(
              l10n.actionDetailAlreadyUndone,
              style: type.body.copyWith(color: colors.textSecondary),
            )
          else if (!action.reversible) ...[
            Text(
              l10n.actionDetailUndoUnavailable,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space1),
            Text(
              actionManualPath(l10n, action),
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
  GoRouter.maybeOf(
    context,
  )?.push('/threads/${Uri.encodeComponent(threadId)}');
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
