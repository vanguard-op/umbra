import 'package:flutter/widgets.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../theme/generated/umbra_tokens.dart';

/// The single-column posture Screens 9-11 keep, with a reading width on tablet
/// and desktop instead of a stretched list (branding.md responsive posture).
double friendsContentWidth(BuildContext context) {
  final tokens = context.umbra;
  return switch (tokens.deviceClass) {
    UmbraDeviceClass.mobile => double.infinity,
    UmbraDeviceClass.tablet => tokens.spacing.space8 * 12,
    UmbraDeviceClass.desktop => tokens.spacing.space8 * 14,
  };
}

double friendsHorizontalInset(BuildContext context) {
  final tokens = context.umbra;
  return tokens.deviceClass == UmbraDeviceClass.mobile
      ? tokens.spacing.space5
      : tokens.spacing.space6;
}
