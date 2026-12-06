import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';
import '../../theme/generated/umbra_tokens.dart';

/// The two flat planes the quiet editorial canvas uses.
enum UmbraSurfaceTone {
  /// The paper-like page canvas (`ink-100`).
  canvas,

  /// A second plane separated by shade (`ink-200`).
  secondary,
}

/// A flat, token-bound plane.
///
/// Shade separates it from the page before a hairline does, matching the
/// design direction. It deliberately carries no shadow: shadows belong only to
/// floating layers such as sheets and dialogs.
class UmbraSurface extends StatelessWidget {
  const UmbraSurface({
    super.key,
    required this.child,
    this.tone = UmbraSurfaceTone.secondary,
    this.padding,
    this.border = false,
    this.borderRadius = UmbraRadii.md,
    this.onTap,
  });

  final Widget child;
  final UmbraSurfaceTone tone;
  final EdgeInsetsGeometry? padding;
  final bool border;
  final double borderRadius;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final background = switch (tone) {
      UmbraSurfaceTone.canvas => colors.surface,
      UmbraSurfaceTone.secondary => colors.surfaceSecondary,
    };
    final radius = BorderRadius.circular(borderRadius);
    final decoration = BoxDecoration(
      color: background,
      borderRadius: radius,
      border: border ? Border.all(color: colors.border) : null,
    );

    Widget content = child;
    if (padding != null) {
      content = Padding(padding: padding!, child: content);
    }

    if (onTap == null) {
      return DecoratedBox(decoration: decoration, child: content);
    }

    return DecoratedBox(
      decoration: decoration,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(onTap: onTap, borderRadius: radius, child: content),
      ),
    );
  }
}
