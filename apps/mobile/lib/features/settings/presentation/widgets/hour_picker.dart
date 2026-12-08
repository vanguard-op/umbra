import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/settings_format.dart';

/// The Screen 18 digest-hour choice.
///
/// It returns the chosen hour to the notification form, which owns the draft,
/// and marks the current one so the sheet never hides the active choice.
abstract final class HourPicker {
  static Future<int?> show(BuildContext context, {required int current}) {
    return showModalBottomSheet<int>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => SizedBox(
        height: MediaQuery.sizeOf(context).height * 0.7,
        child: _HourPickerBody(current: current),
      ),
    );
  }
}

class _HourPickerBody extends StatelessWidget {
  const _HourPickerBody({required this.current});

  final int current;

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
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    l10n.settingsDigestHourLabel,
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
            Expanded(
              child: ListView.separated(
                itemCount: 24,
                separatorBuilder: (context, index) =>
                    Divider(height: spacing.space1, color: colors.border),
                itemBuilder: (context, hour) {
                  final selected = hour == current;
                  return UmbraListRow(
                    title: formatDigestHour(hour),
                    trailing: selected
                        ? Icon(
                            Icons.check,
                            size: sizing.iconMd,
                            color: colors.dusk700,
                          )
                        : null,
                    onTap: () => Navigator.of(context).pop(hour),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}
