import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../memory/data/memory_format.dart';
import '../../../memory/data/memory_models.dart';
import '../../controllers/home_controller.dart';
import '../../data/home_models.dart';

/// Screen 6 Your shadow card (FEAT-002).
///
/// It names the owner's own shadow and carries the three declared states: a
/// start prompt when no conversation exists, a quiet opening once it does,
/// and the statement of a memory waiting for confirmation. The decision card
/// above stays the screen's focus, so this card keeps the secondary plane and
/// the smaller type.
class HomeShadowCard extends ConsumerStatefulWidget {
  const HomeShadowCard({
    super.key,
    required this.shadowName,
    required this.thread,
    required this.proposal,
    required this.threadProposal,
    required this.failed,
    required this.onOpen,
    required this.onRetry,
  });

  final String? shadowName;
  final ThreadListItem? thread;
  final ShadowMemory? proposal;

  /// The thread proposal waiting in the owner-shadow conversation, when one
  /// does (Screen 6 Your shadow card Thread proposal, FEAT-004).
  final HomeThreadProposal? threadProposal;
  final bool failed;

  /// Opens the owner-shadow conversation at the given thread.
  final ValueChanged<String> onOpen;

  final VoidCallback onRetry;

  @override
  ConsumerState<HomeShadowCard> createState() => _HomeShadowCardState();
}

class _HomeShadowCardState extends ConsumerState<HomeShadowCard> {
  bool _opening = false;
  bool _failedToCreate = false;

  Future<void> _tap() async {
    if (_opening) {
      return;
    }
    final thread = widget.thread;
    if (thread != null) {
      widget.onOpen(thread.thread.id);
      return;
    }
    setState(() {
      _opening = true;
      _failedToCreate = false;
    });
    final result = await ref
        .read(homeControllerProvider.notifier)
        .openOwnerShadow();
    if (!mounted) {
      return;
    }
    setState(() => _opening = false);
    final created = result.thread;
    if (created == null) {
      setState(() => _failedToCreate = true);
      return;
    }
    widget.onOpen(created.id);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final name = widget.shadowName?.trim() ?? '';
    final displayName = name.isEmpty ? l10n.threadYourShadow : name;
    final proposal = widget.proposal;
    final threadProposal = widget.threadProposal;
    final thread = widget.thread;

    // A failed read with a cached name keeps the card usable and explains the
    // retry beneath it; only a card that cannot name the shadow replaces its
    // whole body with the error.
    if (widget.failed && name.isEmpty) {
      return UmbraSurface(
        tone: UmbraSurfaceTone.secondary,
        padding: EdgeInsets.all(spacing.space5),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              l10n.homeShadowHeading,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space2),
            UmbraInlineNotice(
              message: l10n.homeShadowError,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: widget.onRetry,
            ),
          ],
        ),
      );
    }

    final stateText = proposal != null
        ? l10n.homeShadowProposal
        : threadProposal != null
        ? l10n.homeShadowThreadProposal(threadProposal.recipientName)
        : thread != null
        ? l10n.homeShadowDefault(displayName)
        : l10n.homeShadowStart(displayName);
    final actionLabel = proposal != null
        ? l10n.homeShadowProposalAction
        : threadProposal != null
        ? l10n.homeShadowThreadProposalAction
        : thread != null
        ? l10n.homeShadowOpenAction
        : l10n.homeShadowStartAction;

    final semanticsLabel = [
      '${l10n.homeShadowHeading}: $displayName',
      stateText,
      if (proposal != null)
        '${memoryKindLabel(l10n, proposal.kind)}. ${proposal.content}',
      if (threadProposal != null) threadProposal.recipientName,
      actionLabel,
    ].join('. ');

    return Semantics(
      container: true,
      button: true,
      label: semanticsLabel,
      child: ExcludeSemantics(
        child: UmbraSurface(
          tone: UmbraSurfaceTone.secondary,
          padding: EdgeInsets.all(spacing.space5),
          onTap: _opening ? null : _tap,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    Icons.nights_stay_outlined,
                    size: sizing.iconLg,
                    color: colors.dusk700,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          l10n.homeShadowHeading,
                          style: type.label.copyWith(
                            color: colors.textSecondary,
                          ),
                        ),
                        SizedBox(height: spacing.space1),
                        Text(
                          displayName,
                          style: type.heading2.copyWith(
                            color: colors.textPrimary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (_opening)
                    SizedBox(
                      width: sizing.iconMd,
                      height: sizing.iconMd,
                      child: CircularProgressIndicator(
                        color: colors.dusk700,
                        strokeWidth: spacing.space1 / 2,
                      ),
                    )
                  else
                    Icon(
                      Icons.chevron_right,
                      size: sizing.iconMd,
                      color: colors.textSecondary,
                    ),
                ],
              ),
              SizedBox(height: spacing.space3),
              if (proposal != null) ...[
                // Quiet text rather than badges: at the largest text scale a
                // badge's fixed row cannot wrap, while this line does.
                Wrap(
                  spacing: spacing.space2,
                  runSpacing: spacing.space1,
                  children: [
                    Text(
                      memoryKindLabel(l10n, proposal.kind),
                      style: type.label.copyWith(color: colors.textSecondary),
                    ),
                    Text(
                      l10n.memoryStatusProposed,
                      style: type.label.copyWith(color: colors.clay700),
                    ),
                  ],
                ),
                SizedBox(height: spacing.space2),
                Text(
                  proposal.content,
                  style: type.bodyLg.copyWith(color: colors.textPrimary),
                ),
                SizedBox(height: spacing.space2),
                Text(
                  stateText,
                  style: type.caption.copyWith(color: colors.textSecondary),
                ),
              ] else if (threadProposal != null) ...[
                Text(
                  l10n.homeShadowThreadProposalLabel,
                  style: type.label.copyWith(color: colors.clay700),
                ),
                SizedBox(height: spacing.space1),
                Text(
                  threadProposal.recipientName,
                  style: type.bodyLg.copyWith(color: colors.textPrimary),
                ),
                SizedBox(height: spacing.space2),
                Text(
                  stateText,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
              ] else
                Text(
                  stateText,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
              SizedBox(height: spacing.space2),
              Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  actionLabel,
                  style: type.label.copyWith(color: colors.dusk700),
                ),
              ),
              if (_failedToCreate) ...[
                SizedBox(height: spacing.space3),
                UmbraInlineNotice(
                  message: l10n.homeShadowCreateError,
                  tone: UmbraNoticeTone.danger,
                  actionLabel: l10n.retryLabel,
                  onAction: _tap,
                  liveRegion: true,
                ),
              ],
              if (widget.failed) ...[
                SizedBox(height: spacing.space3),
                UmbraInlineNotice(
                  message: l10n.homeShadowError,
                  tone: UmbraNoticeTone.warning,
                  actionLabel: l10n.retryLabel,
                  onAction: widget.onRetry,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
