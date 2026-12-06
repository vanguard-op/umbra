import 'package:flutter/widgets.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// Screen gutters from the token scale, wider on the pointer device classes.
double homeGutter(BuildContext context) {
  final device = context.umbra.deviceClass;
  return switch (device) {
    UmbraDeviceClass.mobile ||
    UmbraDeviceClass.phablet => context.umbraSpace.space6,
    _ => context.umbraSpace.space8,
  };
}

/// A calm reading measure on tablet and desktop, full width on touch phones.
double homeContentWidth(BuildContext context) {
  final device = context.umbra.deviceClass;
  return switch (device) {
    UmbraDeviceClass.mobile || UmbraDeviceClass.phablet => double.infinity,
    _ => context.umbraSpace.space8 * 12,
  };
}
