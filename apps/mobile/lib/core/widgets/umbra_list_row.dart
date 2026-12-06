import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';
import '../../theme/generated/umbra_tokens.dart';

/// One row in a quiet list.
///
/// The row carries a title, an optional supporting line, metadata, and leading
/// and trailing slots. It meets the 44-pixel touch target when it is tappable, and
/// an optional hairline can separate it from the next row.
class UmbraListRow extends StatelessWidget {
  const UmbraListRow({
    super.key,
    required this.title,
    this.subtitle,
    this.meta,
    this.leading,
    this.trailing,
    this.onTap,
    this.showDivider = false,
  });

  final String title;
  final String? subtitle;
  final String? meta;
  final Widget? leading;
  final Widget? trailing;
  final VoidCallback? onTap;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final row = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: spacing.space4,
              vertical: spacing.space3,
            ),
            child: Row(
              children: [
                if (leading != null) ...[
                  leading!,
                  SizedBox(width: spacing.space3),
                ],
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              title,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: type.bodyLg.copyWith(
                                color: colors.textPrimary,
                              ),
                            ),
                          ),
                          if (meta != null) ...[
                            SizedBox(width: spacing.space2),
                            Text(
                              meta!,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: context.umbraMono.copyWith(
                                color: colors.textSecondary,
                              ),
                            ),
                          ],
                        ],
                      ),
                      if (subtitle != null) ...[
                        SizedBox(height: spacing.space1),
                        Text(
                          subtitle!,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: type.body.copyWith(
                            color: colors.textSecondary,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (trailing != null) ...[
                  SizedBox(width: spacing.space3),
                  trailing!,
                ],
              ],
            ),
          ),
        ),
      ),
    );

    if (!showDivider) {
      return row;
    }

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        row,
        Divider(height: spacing.space1, thickness: 1, color: colors.border),
      ],
    );
  }
}
