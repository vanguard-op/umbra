import 'package:flutter/widgets.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../theme/generated/umbra_tokens.dart';

/// Screen 8's gutters and reading measure, from the token scale.
double threadGutter(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile ||
    UmbraDeviceClass.phablet => context.umbraSpace.space6,
    _ => context.umbraSpace.space8,
  };
}

double threadReadingWidth(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile || UmbraDeviceClass.phablet => double.infinity,
    _ => context.umbraSpace.space8 * 10,
  };
}
