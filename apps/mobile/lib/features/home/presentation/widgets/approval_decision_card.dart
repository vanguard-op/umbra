import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/telemetry/telemetry_event.dart';
import '../../../../core/telemetry/telemetry_providers.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import 'relative_time.dart';

/// The single card that needs a decision (Screen 6 Visual Focus).
///
/// It names the action and its expiry and opens the thread carrying the
/// approval. The tinted surface and the primary action keep it above the
/// quieter active-thread list, and it paints as soon as the approvals read
/// resolves so the prompt lands inside the NFR-004 visibility budget.
class ApprovalDecisionCard extends ConsumerWidget {
  const ApprovalDecisionCard({
    super.key,
    required this.item,
    required this.pendingCount,
    required this.now,
    this.threadKind,
  });

  final ApprovalListItem item;
  final int pendingCount;
  final DateTime now;

  /// The thread kind is the EVT-009 payload; it is null when the thread list
  /// did not load, and the tap then navigates without a telemetry claim.
  final String? threadKind;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.dusk100,
        borderRadius: BorderRadius.circular(UmbraRadii.lg),
        border: Border.all(color: colors.dusk300),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.homeDecisionLabel,
            style: tokens.typography.label.copyWith(
              color: colors.dusk700,
              fontWeight: FontWeight.w600,
            ),
          ),
          SizedBox(height: space.space2),
          Semantics(
            header: true,
            child: Text(
              item.action.description,
              style: tokens.typography.heading1.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space2),
          Text(
            l10n.homeDecisionDetail,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space1),
          Text(
            l10n.homeDecisionExpires(
              formatRelativeTime(context, item.approval.expiresAt, now),
            ),
            style: tokens.typography.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
          SizedBox(height: space.space4),
          FilledButton(
            onPressed: () => _open(context, ref),
            child: Text(l10n.homeReviewApprovals(pendingCount)),
          ),
        ],
      ),
    );
  }

  void _open(BuildContext context, WidgetRef ref) {
    final kind = threadKind;
    if (kind != null) {
      ref
          .read(telemetryClientProvider)
          .track(TelemetryEvents.threadOpened, properties: {'kind': kind});
    }
    context.go('/threads/${Uri.encodeComponent(item.action.threadId)}');
  }
}
