import 'package:flutter/widgets.dart';

/// The shared motion contract for the app shell and the widget kit.
///
/// The generated token layer carries colour, type, spacing, sizing, radius, and
/// shadow values, but no motion values (`docs/Umbra/branding.md` Design
/// Character). The short, calm durations live here so no call site inlines a
/// `Duration`, and every animation resolves through [resolve] so the system
/// reduced-motion preference wins.
abstract final class UmbraMotion {
  /// A state change such as a tab indicator or a label colour.
  static const Duration fast = Duration(milliseconds: 120);

  /// The reveal of a small floating or inline element.
  static const Duration base = Duration(milliseconds: 180);

  /// A slow, quiet breath for loading skeletons.
  static const Duration pulse = Duration(milliseconds: 1200);

  /// Calm and weighty, with no bounce (`branding.md` Design Character).
  static const Curve curve = Curves.easeOutCubic;

  /// Collapses [duration] to zero when the system asks for reduced motion.
  static Duration resolve(BuildContext context, Duration duration) {
    if (MediaQuery.disableAnimationsOf(context)) {
      return Duration.zero;
    }
    return duration;
  }

  /// The eased curve, or a flat curve under reduced motion.
  static Curve curveFor(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context)) {
      return Curves.linear;
    }
    return curve;
  }
}
