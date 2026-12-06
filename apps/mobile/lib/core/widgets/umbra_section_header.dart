import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';

/// A section title with an optional supporting line and one quiet action.
///
/// The title takes the heading role, the supporting line the body role, and
/// the action is a ghost link in the single dusk accent.
class UmbraSectionHeader extends StatelessWidget {
  const UmbraSectionHeader({
    super.key,
    required this.title,
    this.subtitle,
    this.actionLabel,
    this.onAction,
  });

  final String title;
  final String? subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final showAction = actionLabel != null && onAction != null;

    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        Expanded(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: type.heading2.copyWith(color: colors.textPrimary),
              ),
              if (subtitle != null) ...[
                SizedBox(height: spacing.space1),
                Text(
                  subtitle!,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
              ],
            ],
          ),
        ),
        if (showAction) ...[
          SizedBox(width: spacing.space3),
          TextButton(
            onPressed: onAction,
            style: TextButton.styleFrom(foregroundColor: colors.dusk700),
            child: Text(actionLabel!),
          ),
        ],
      ],
    );
  }
}
