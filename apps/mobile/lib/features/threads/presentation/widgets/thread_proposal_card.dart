import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/thread_controller.dart';
import '../../data/thread_models.dart';
import 'thread_proposal_editor.dart';

/// The thread the owner's shadow proposes, inside the owner-shadow
/// conversation (Screen 8 Thread proposal card; FEAT-004, Flow 12).
///
/// The card names the friend, states the live consent, shows the draft
/// opening message, and offers Send, Edit, and Cancel. Consent none disables
/// Send with the notice; a policy block offers Cancel only; a refused send
/// keeps the proposal and refreshes its consent. A submitted proposal becomes
/// the spawned thread card in the parent.
class ThreadProposalCard extends ConsumerStatefulWidget {
  const ThreadProposalCard({
    super.key,
    required this.threadId,
    required this.card,
    this.onCancelled,
  });

  final String threadId;
  final ThreadProposalCardEntity card;

  /// Reports a cancelled proposal so the conversation can state that nothing
  /// was sent (Screen 8 Thread proposal card, Flow 12 path C).
  final VoidCallback? onCancelled;

  @override
  ConsumerState<ThreadProposalCard> createState() =>
      _ThreadProposalCardState();
}

class _ThreadProposalCardState extends ConsumerState<ThreadProposalCard> {
  bool _sending = false;
  bool _cancelling = false;
  bool _failed = false;
  bool _cancelFailed = false;

  Future<void> _send() async {
    if (_sending) {
      return;
    }
    setState(() {
      _sending = true;
      _failed = false;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .sendThreadProposal(widget.card.proposal.id);
    if (!mounted) {
      return;
    }
    setState(() {
      _sending = false;
      _failed = result.failure != null;
    });
  }

  Future<void> _cancel() async {
    if (_cancelling) {
      return;
    }
    setState(() {
      _cancelling = true;
      _cancelFailed = false;
    });
    final result = await ref
        .read(threadControllerProvider(widget.threadId).notifier)
        .cancelThreadProposal(widget.card.proposal.id);
    if (!mounted) {
      return;
    }
    setState(() {
      _cancelling = false;
      _cancelFailed = result.failure != null;
    });
    if (result.failure == null) {
      widget.onCancelled?.call();
    }
  }

  Future<void> _edit() async {
    await ThreadProposalEditorSheet.show(
      context,
      threadId: widget.threadId,
      card: widget.card,
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final card = widget.card;
    final consentLabel = switch (card.shadowConsent) {
      'persistent' => l10n.consentBadgePersistent,
      'one_time' => l10n.consentBadgeOneTime,
      _ => l10n.consentBadgeNone,
    };
    final blocked = card.policyBlocked;
    final consentNone = card.consentNone;
    final busy = _sending || _cancelling;

    return Semantics(
      container: true,
      liveRegion: true,
      child: UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        border: true,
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
                  label: l10n.threadProposalTitle,
                  tone: UmbraBadgeTone.info,
                  icon: Icons.auto_awesome_outlined,
                ),
                UmbraBadge(
                  label: consentLabel,
                  tone: consentNone
                      ? UmbraBadgeTone.warning
                      : UmbraBadgeTone.neutral,
                ),
              ],
            ),
            SizedBox(height: spacing.space3),
            Text(
              l10n.threadProposalWith(card.recipient.displayName),
              style: type.bodyLg.copyWith(color: colors.textPrimary),
            ),
            SizedBox(height: spacing.space3),
            Text(
              l10n.threadProposalDraftLabel,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space1),
            Text(
              card.proposal.draftBody,
              style: type.body.copyWith(color: colors.textPrimary),
            ),
            if (blocked) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.threadProposalPolicyBlocked(
                  card.policyReason?.trim().isNotEmpty ?? false
                      ? card.policyReason!.trim()
                      : l10n.threadProposalPolicyBlockedFallback,
                ),
                tone: UmbraNoticeTone.danger,
                icon: Icons.gpp_maybe_outlined,
                liveRegion: true,
              ),
            ] else if (consentNone) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.threadProposalConsentNone,
                tone: UmbraNoticeTone.warning,
                icon: Icons.lock_outline,
                liveRegion: true,
              ),
            ],
            if (_failed) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.threadProposalSendError,
                tone: UmbraNoticeTone.danger,
                actionLabel: l10n.retryLabel,
                onAction: _send,
                liveRegion: true,
              ),
            ],
            if (_cancelFailed) ...[
              SizedBox(height: spacing.space3),
              UmbraInlineNotice(
                message: l10n.threadProposalCancelError,
                tone: UmbraNoticeTone.danger,
                actionLabel: l10n.retryLabel,
                onAction: _cancel,
                liveRegion: true,
              ),
            ],
            SizedBox(height: spacing.space3),
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space2,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                if (!blocked)
                  UmbraButton(
                    label: l10n.threadProposalSend,
                    onPressed: consentNone || busy ? null : _send,
                    loading: _sending,
                  ),
                if (!blocked)
                  UmbraButton(
                    label: l10n.threadProposalEdit,
                    variant: UmbraButtonVariant.secondary,
                    onPressed: busy ? null : _edit,
                  ),
                UmbraButton(
                  label: l10n.threadProposalCancel,
                  variant: UmbraButtonVariant.ghost,
                  onPressed: busy ? null : _cancel,
                  loading: _cancelling,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
