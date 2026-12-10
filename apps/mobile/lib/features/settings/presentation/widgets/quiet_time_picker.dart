import 'package:flutter/material.dart';

/// The Screen 18 quiet-hours time choice.
///
/// It always presents the dial in 24-hour time, matching how the quiet window
/// is stored and read back, and returns the chosen clock time to the
/// notification form, which owns the draft.
abstract final class QuietTimePicker {
  static Future<TimeOfDay?> show(
    BuildContext context, {
    required String title,
    required TimeOfDay current,
  }) {
    return showTimePicker(
      context: context,
      initialTime: current,
      initialEntryMode: TimePickerEntryMode.dial,
      helpText: title,
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(alwaysUse24HourFormat: true),
        child: child ?? const SizedBox.shrink(),
      ),
    );
  }
}
