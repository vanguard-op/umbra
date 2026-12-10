import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';

/// The one section header Home uses above every section (Screen 6).
///
/// The title holds the left edge and an optional quiet action holds the right
/// edge on the same row. The action never wraps, so a section action such as
/// "All conversations" stays flush right at every text scale instead of
/// dropping beneath the title.
class HomeSectionHeader extends StatelessWidget {
  const HomeSectionHeader({
    super.key,
    required this.title,
    this.actionLabel,
    this.onAction,
  });

  final String title;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final showAction = actionLabel != null && onAction != null;

    return LayoutBuilder(
      builder: (context, constraints) {
        // The action keeps its natural width so a label like "Notification
        // settings" reads whole; only at the largest text scale does it
        // ellipsize, and the title then takes what remains.
        final actionMax = constraints.maxWidth * 0.6;
        return Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Expanded(
              child: Text(
                title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.heading2.copyWith(color: colors.textPrimary),
              ),
            ),
            if (showAction) ...[
              SizedBox(width: spacing.space3),
              ConstrainedBox(
                constraints: BoxConstraints(maxWidth: actionMax),
                child: TextButton(
                  onPressed: onAction,
                  style: TextButton.styleFrom(
                    foregroundColor: colors.dusk700,
                    padding: EdgeInsets.symmetric(horizontal: spacing.space2),
                  ),
                  child: Text(
                    actionLabel!,
                    maxLines: 1,
                    softWrap: false,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ),
            ],
          ],
        );
      },
    );
  }
}
