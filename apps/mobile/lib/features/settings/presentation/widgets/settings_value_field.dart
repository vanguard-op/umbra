import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The one field chrome for the Screen 18 controls.
///
/// The display name, the read-only email, and the language, time-zone, and
/// digest pickers all draw from the theme's input decoration, so they share the
/// input height token, content padding, and border. A picker opens its sheet on
/// tap and keeps its value on one line with an ellipsis.
class SettingsValueField extends StatelessWidget {
  const SettingsValueField({
    super.key,
    required this.label,
    required this.controller,
    this.onTap,
    this.picker = false,
    this.readOnly = false,
  });

  final String label;
  final TextEditingController controller;
  final VoidCallback? onTap;
  final bool picker;
  final bool readOnly;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final value = controller.text;

    if (!picker) {
      return TextField(
        controller: controller,
        readOnly: readOnly,
        showCursor: false,
        maxLines: 1,
        style: type.body.copyWith(color: colors.textPrimary),
        decoration: InputDecoration(labelText: label),
      );
    }

    final enabled = onTap != null;
    return Semantics(
      button: true,
      enabled: enabled,
      label: '$label, $value',
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            focusColor: colors.dusk100,
            child: InputDecorator(
              decoration: InputDecoration(
                labelText: label,
                suffixIcon: Icon(
                  Icons.expand_more,
                  size: sizing.iconMd,
                  color: colors.textSecondary,
                ),
              ),
              child: Text(
                value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.body.copyWith(
                  color: enabled ? colors.textPrimary : colors.textSecondary,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
