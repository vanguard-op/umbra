import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../memory/data/memory_format.dart';
import '../../../memory/data/memory_models.dart';
import '../../controllers/thread_controller.dart';
import '../thread_format.dart';
import 'memory_proposal_editor.dart';

/// The proposed memory that follows the shadow's reply (Screen 8 Memory
/// proposal, FEAT-002).
///
/// It carries the kind, the statement, the source message time, and the three
/// decisions. Confirming removes it into the Saved card; editing opens the
/// editor; dismissing marks the memory deleted. A failed write keeps the
/// statement proposed and offers a retry in place (Screen 8 Error).
class ThreadMemoryProposalCard extends ConsumerStatefulWidget {
  const ThreadMemoryProposalCard({
    super.key,
    required this.threadId,
    required this.proposal,
    this.sourceTime,
  });

  final String threadId;
  final ShadowMemory proposal;
  final DateTime? sourceTime;

  @override
  ConsumerState<ThreadMemoryProposalCard> createState() =>
      _ThreadMemoryProposalCardState();
}

class _ThreadMemoryProposalCardState
    extends ConsumerState<ThreadMemoryProposalCard> {
  Future<void> Function()? _lastAction;
  bool _busy = false;
  bool _failed = false;

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _failed = false;
      _lastAction = action;
    });
    await action();
    if (!mounted) {
      return;
    }
    setState(() => _busy = false);
  }

  Future<void> _confirm() async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    await _run(() async {
      final result = await controller.confirmProposal();
      if (!mounted) {
        return;
      }
      if (result.failure != null) {
        setState(() => _failed = true);
      }
    });
  }

  Future<void> _dismiss() async {
    final controller = ref.read(
      threadControllerProvider(widget.threadId).notifier,
    );
    await _run(() async {
      final result = await controller.dismissProposal();
      if (!mounted) {
        return;
      }
      if (result.failure != null) {
        setState(() => _failed = true);
      }
    });
  }

  Future<void> _edit() async {
    await MemoryProposalEditorSheet.show(
      context,
      proposal: widget.proposal,
      threadId: widget.threadId,
      sourceTime: widget.sourceTime,
    );
  }

  Future<void> _retry() async {
    final action = _lastAction;
    if (action == null) {
      return;
    }
    await _run(action);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final proposal = widget.proposal;
    final sourceTime = widget.sourceTime;

    return Semantics(
      container: true,
      liveRegion: true,
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        padding: EdgeInsets.all(spacing.space4),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space1,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                UmbraBadge(
                  label: memoryKindLabel(l10n, proposal.kind),
                  tone: UmbraBadgeTone.info,
                ),
                UmbraBadge(
                  label: l10n.memoryStatusProposed,
                  tone: UmbraBadgeTone.warning,
                  icon: Icons.hourglass_empty,
                ),
              ],
            ),
            SizedBox(height: spacing.space3),
            Text(
              l10n.threadMemoryProposalTitle,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space1),
            Text(
              proposal.content,
              style: type.bodyLg.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space2),
            Text(
              sourceTime == null
                  ? l10n.threadMemoryProposalLead
                  : l10n.threadMemoryProposalSource(
                      formatMessageTime(l10n, sourceTime),
                    ),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            if (_failed) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.threadMemoryWriteError,
                tone: UmbraNoticeTone.danger,
                actionLabel: l10n.retryLabel,
                onAction: _retry,
                liveRegion: true,
              ),
            ],
            SizedBox(height: spacing.space3),
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space2,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                UmbraButton(
                  label: l10n.threadMemoryConfirm,
                  onPressed: _busy ? null : _confirm,
                  loading: _busy,
                ),
                UmbraButton(
                  label: l10n.threadMemoryEdit,
                  variant: UmbraButtonVariant.secondary,
                  onPressed: _busy ? null : _edit,
                ),
                TextButton(
                  onPressed: _busy ? null : _dismiss,
                  child: Text(l10n.threadMemoryDismiss),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// The Saved state the card becomes once the owner confirms (Screen 8 Memory
/// proposal Saved).
class ThreadMemorySavedCard extends StatelessWidget {
  const ThreadMemorySavedCard({
    super.key,
    required this.memory,
    required this.onOpenMemory,
  });

  final ShadowMemory memory;
  final VoidCallback onOpenMemory;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space1,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    Icons.check_circle_outline,
                    size: sizing.iconSm,
                    color: colors.dusk700,
                  ),
                  SizedBox(width: spacing.space1),
                  Text(
                    l10n.threadMemorySavedTitle,
                    style: type.label.copyWith(color: colors.dusk700),
                  ),
                ],
              ),
              UmbraBadge(label: memoryKindLabel(l10n, memory.kind)),
            ],
          ),
          SizedBox(height: spacing.space2),
          Text(
            memory.content,
            style: type.bodyLg.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.threadMemorySavedLead,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space2),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: onOpenMemory,
              style: TextButton.styleFrom(foregroundColor: colors.dusk700),
              child: Text(l10n.threadMemorySavedOpen),
            ),
          ),
        ],
      ),
    );
  }
}
