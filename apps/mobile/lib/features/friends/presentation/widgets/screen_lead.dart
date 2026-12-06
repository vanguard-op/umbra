import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';

/// The quiet supporting line under a screen title.
///
/// Long supporting copy belongs in the body rather than the app bar, where a
/// single line would ellipsize the point away on a phone.
class ScreenLead extends StatelessWidget {
  const ScreenLead({super.key, required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final type = context.umbraType;

    return Text(text, style: type.body.copyWith(color: colors.textSecondary));
  }
}
