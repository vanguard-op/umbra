import 'package:flutter/material.dart';

/// A token-bound text field.
///
/// The border, fill, focus ring, and error colours come from the theme's input
/// decoration; the label, hint, helper, and error text keep the declared input
/// states without a local palette.
class UmbraField extends StatelessWidget {
  const UmbraField({
    super.key,
    this.label,
    this.hint,
    this.helper,
    this.errorText,
    this.controller,
    this.focusNode,
    this.onChanged,
    this.onSubmitted,
    this.keyboardType,
    this.textInputAction,
    this.obscureText = false,
    this.enabled = true,
    this.readOnly = false,
    this.autofocus = false,
    this.maxLines = 1,
    this.minLines,
    this.maxLength,
    this.hintMaxLines,
    this.suffixIcon,
  });

  final String? label;
  final String? hint;
  final String? helper;
  final String? errorText;
  final TextEditingController? controller;
  final FocusNode? focusNode;
  final ValueChanged<String>? onChanged;
  final ValueChanged<String>? onSubmitted;
  final TextInputType? keyboardType;
  final TextInputAction? textInputAction;
  final bool obscureText;
  final bool enabled;
  final bool readOnly;
  final bool autofocus;
  final int maxLines;
  final int? minLines;
  final int? maxLength;

  /// Clamps the hint to this many lines and ellipsizes the rest, so a long
  /// hint never grows a one-line field (Screen 8 Intent composer Empty).
  final int? hintMaxLines;
  final Widget? suffixIcon;

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      focusNode: focusNode,
      onChanged: onChanged,
      onSubmitted: onSubmitted,
      keyboardType: keyboardType,
      textInputAction: textInputAction,
      obscureText: obscureText,
      enabled: enabled,
      readOnly: readOnly,
      autofocus: autofocus,
      maxLines: maxLines,
      minLines: minLines,
      maxLength: maxLength,
      decoration: InputDecoration(
        hintMaxLines: hintMaxLines,
        labelText: label,
        hintText: hint,
        helperText: helper,
        errorText: errorText,
        suffixIcon: suffixIcon,
      ),
    );
  }
}
