import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/digest_models.dart';
import '../digest_format.dart';

/// One digest item row (Screen 27 Digest item row).
///
/// A ready row opens its thread or Action Detail. A row whose target is gone or
/// failed keeps its place, says so, and opens nothing (Screen 27 Unavailable).
class DigestItemRow extends StatelessWidget {
  const DigestItemRow({
    super.key,
    required this.row,
    required this.now,
    required this.onOpen,
    this.showDivider = false,
  });

  final DigestRow row;
  final DateTime now;
  final VoidCallback onOpen;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final ready = row.isReady;
    final stale = digestApprovalStale(row, now);

    return UmbraListRow(
      title: digestRowTitle(l10n, row),
      subtitle: digestRowSupporting(l10n, row),
      meta: digestRowMeta(l10n, row, now),
      onTap: ready ? onOpen : null,
      showDivider: showDivider,
      trailing: Icon(
        switch (row.state) {
          DigestRowState.gone => Icons.link_off,
          DigestRowState.failed => Icons.error_outline,
          DigestRowState.ready =>
            stale ? Icons.hourglass_bottom : Icons.chevron_right,
        },
        size: sizing.iconMd,
        color: stale
            ? colors.clay700
            : (ready ? colors.dusk700 : colors.textSecondary),
      ),
    );
  }
}
