import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';

/// The Screen 18 language choice.
///
/// It returns the chosen locale value to the profile form, which owns the
/// draft, and marks the current one so the sheet never hides the active
/// choice. The sheet carries only the launch locales the profile offers.
abstract final class LocalePicker {
  static Future<String?> show(
    BuildContext context, {
    required String current,
    required Map<String, String> options,
  }) {
    return showModalBottomSheet<String>(
      context: context,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) =>
          _LocalePickerBody(current: current, options: options),
    );
  }
}

class _LocalePickerBody extends StatelessWidget {
  const _LocalePickerBody({required this.current, required this.options});

  final String current;
  final Map<String, String> options;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return SafeArea(
      top: false,
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          spacing.space5,
          spacing.space2,
          spacing.space5,
          spacing.space5,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    l10n.localeLabel,
                    style: type.heading2.copyWith(color: colors.textPrimary),
                  ),
                ),
                IconButton(
                  tooltip: l10n.settingsPrivacyClose,
                  icon: Icon(
                    Icons.close,
                    size: sizing.iconMd,
                    color: colors.textSecondary,
                  ),
                  onPressed: () => Navigator.of(context).pop(),
                ),
              ],
            ),
            SizedBox(height: spacing.space2),
            for (final entry in options.entries)
              UmbraListRow(
                title: entry.value,
                trailing: entry.key == current
                    ? Icon(
                        Icons.check,
                        size: sizing.iconMd,
                        color: colors.dusk700,
                      )
                    : null,
                onTap: () => Navigator.of(context).pop(entry.key),
              ),
          ],
        ),
      ),
    );
  }
}
