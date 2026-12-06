import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';
import '../../theme/generated/umbra_tokens.dart';

/// The four actions the kit exposes, mapped to the component token table.
enum UmbraButtonVariant { primary, secondary, ghost, destructive }

/// A token-bound action.
///
/// The background, foreground, border, height, padding, and radius all come
/// from the generated component tokens; the label uses the theme's label role.
/// A submitting action disables itself and swaps its leading glyph for a
/// progress indicator without changing its width.
class UmbraButton extends StatelessWidget {
  const UmbraButton({
    super.key,
    required this.label,
    this.onPressed,
    this.variant = UmbraButtonVariant.primary,
    this.icon,
    this.expand = false,
    this.loading = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final UmbraButtonVariant variant;
  final IconData? icon;
  final bool expand;
  final bool loading;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final variantTokens = switch (variant) {
      UmbraButtonVariant.primary => tokens.buttons.primary,
      UmbraButtonVariant.secondary => tokens.buttons.secondary,
      UmbraButtonVariant.ghost => tokens.buttons.ghost,
      UmbraButtonVariant.destructive => tokens.buttons.destructive,
    };
    final size = tokens.sizing;
    final spacing = tokens.spacing;

    final child = Row(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (loading) ...[
          SizedBox(
            width: size.iconSm,
            height: size.iconSm,
            child: CircularProgressIndicator(color: variantTokens.foreground),
          ),
          SizedBox(width: spacing.space2),
        ] else if (icon != null) ...[
          Icon(icon, size: size.iconMd),
          SizedBox(width: spacing.space2),
        ],
        Flexible(
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
          ),
        ),
      ],
    );

    final style = _buttonStyle(variantTokens, tokens.typography.label);
    final button = variant == UmbraButtonVariant.ghost
        ? TextButton(
            onPressed: loading ? null : onPressed,
            style: style,
            child: child,
          )
        : FilledButton(
            onPressed: loading ? null : onPressed,
            style: style,
            child: child,
          );

    if (expand) {
      return SizedBox(width: double.infinity, child: button);
    }
    return button;
  }

  ButtonStyle _buttonStyle(UmbraButtonVariantTokens variant, TextStyle label) {
    return ButtonStyle(
      backgroundColor: WidgetStateProperty.resolveWith((states) {
        if (states.contains(WidgetState.disabled)) {
          // Scale the existing alpha so a transparent ghost button stays
          // transparent instead of becoming a translucent black pill.
          return variant.background.withValues(
            alpha: variant.background.a * variant.disabledOpacity,
          );
        }
        if (states.contains(WidgetState.pressed)) {
          return variant.pressedBackground;
        }
        if (states.contains(WidgetState.hovered)) {
          return variant.hoverBackground;
        }
        return variant.background;
      }),
      foregroundColor: WidgetStateProperty.resolveWith((states) {
        if (states.contains(WidgetState.disabled)) {
          return variant.foreground.withValues(
            alpha: variant.foreground.a * variant.disabledOpacity,
          );
        }
        if (states.contains(WidgetState.pressed)) {
          return variant.pressedForeground;
        }
        if (states.contains(WidgetState.hovered)) {
          return variant.hoverForeground;
        }
        return variant.foreground;
      }),
      side: variant.borderWidth == 0
          ? null
          : WidgetStatePropertyAll(
              BorderSide(
                color: variant.borderColor,
                width: variant.borderWidth,
              ),
            ),
      minimumSize: WidgetStatePropertyAll(Size(0, variant.height)),
      padding: WidgetStatePropertyAll(
        EdgeInsets.symmetric(
          horizontal: variant.paddingInline,
          vertical: variant.paddingBlock,
        ),
      ),
      shape: WidgetStatePropertyAll(
        RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(variant.borderRadius),
        ),
      ),
      textStyle: WidgetStatePropertyAll(label),
      elevation: const WidgetStatePropertyAll(0),
      tapTargetSize: MaterialTapTargetSize.padded,
    );
  }
}
