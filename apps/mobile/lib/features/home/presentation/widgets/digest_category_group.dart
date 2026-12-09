import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/digest_models.dart';
import '../digest_format.dart';
import 'digest_item_row.dart';

/// One digest category with its count and rows (Screen 27 Category group).
///
/// When the digest holds more than 20 items every non-approval category
/// collapses to its count and opens on tap (Screen 27 Grouped). The approvals
/// still waiting stay expanded because they own the screen (Screen 27 Visual
/// Focus).
class DigestCategoryGroup extends StatelessWidget {
  const DigestCategoryGroup({
    super.key,
    required this.category,
    required this.count,
    required this.rows,
    required this.grouped,
    required this.expanded,
    required this.primary,
    required this.now,
    required this.onToggle,
    required this.onOpen,
  });

  final String category;
  final int count;
  final List<DigestRow> rows;
  final bool grouped;
  final bool expanded;
  final bool primary;
  final DateTime now;
  final VoidCallback? onToggle;
  final void Function(DigestRow row) onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final collapsible = grouped && !primary && onToggle != null;
    final showRows = primary || !grouped || expanded;

    final header = Semantics(
      button: collapsible,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: collapsible ? onToggle : null,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: sizing.buttonHeight),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    digestCategoryLabel(l10n, category),
                    style: context.umbraType.heading2.copyWith(
                      color: context.umbraColors.textPrimary,
                    ),
                  ),
                ),
                SizedBox(width: spacing.space2),
                UmbraBadge(
                  label: l10n.digestItemCount(count),
                  tone: primary
                      ? UmbraBadgeTone.info
                      : UmbraBadgeTone.neutral,
                ),
                if (collapsible) ...[
                  SizedBox(width: spacing.space1),
                  Icon(
                    expanded ? Icons.expand_less : Icons.expand_more,
                    size: sizing.iconMd,
                    color: context.umbraColors.textSecondary,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );

    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        header,
        if (showRows) ...[
          SizedBox(height: spacing.space2),
          for (var index = 0; index < rows.length; index++)
            DigestItemRow(
              row: rows[index],
              now: now,
              onOpen: () => onOpen(rows[index]),
              showDivider: index < rows.length - 1,
            ),
        ],
      ],
    );

    return primary
        ? UmbraSurface(
            tone: UmbraSurfaceTone.secondary,
            padding: EdgeInsets.all(spacing.space4),
            child: content,
          )
        : content;
  }
}
