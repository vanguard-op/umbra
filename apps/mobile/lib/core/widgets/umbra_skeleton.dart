import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';
import '../../theme/generated/umbra_tokens.dart';
import 'umbra_motion.dart';

/// A loading placeholder shaped like a line or a block in the final layout.
///
/// It breathes between the two neutral surface shades rather than pulsing a
/// literal opacity, so every value still comes from the token set. Reduced
/// motion holds it at the quieter shade.
class UmbraSkeleton extends StatefulWidget {
  const UmbraSkeleton({
    super.key,
    this.width,
    required this.height,
    this.borderRadius = UmbraRadii.sm,
  });

  final double? width;
  final double height;
  final double borderRadius;

  @override
  State<UmbraSkeleton> createState() => _UmbraSkeletonState();
}

class _UmbraSkeletonState extends State<UmbraSkeleton>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final CurvedAnimation _curve;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: UmbraMotion.pulse);
    _curve = CurvedAnimation(parent: _controller, curve: UmbraMotion.curve);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _controller.stop();
    } else if (!_controller.isAnimating) {
      _controller.repeat(reverse: true);
    }
  }

  @override
  void dispose() {
    _curve.dispose();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final radius = BorderRadius.circular(widget.borderRadius);
    final reduceMotion = MediaQuery.disableAnimationsOf(context);

    return SizedBox(
      width: widget.width ?? double.infinity,
      height: widget.height,
      child: AnimatedBuilder(
        animation: _controller,
        builder: (context, child) {
          final color = reduceMotion
              ? colors.ink200
              : Color.lerp(colors.ink200, colors.ink300, _curve.value)!;
          return DecoratedBox(
            decoration: BoxDecoration(color: color, borderRadius: radius),
          );
        },
      ),
    );
  }
}
