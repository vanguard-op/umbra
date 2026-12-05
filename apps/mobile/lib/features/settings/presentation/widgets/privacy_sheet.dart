import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/settings_controller.dart';

/// The privacy and data controls Screen 18's link opens.
///
/// It keeps the analytics choice on the device and hands it to the shared
/// telemetry client; the rest of the privacy copy names the controls that live
/// on Shadow Memory (FEAT-002, `docs/Umbra/analytics.md`).
class SettingsPrivacySheet extends ConsumerStatefulWidget {
  const SettingsPrivacySheet({super.key});

  @override
  ConsumerState<SettingsPrivacySheet> createState() =>
      _SettingsPrivacySheetState();
}

class _SettingsPrivacySheetState extends ConsumerState<SettingsPrivacySheet> {
  bool _saved = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final consent =
        ref.watch(settingsControllerProvider).value?.analyticsConsent ?? false;
    final inset = space.space5;

    return SafeArea(
      child: Padding(
        padding: EdgeInsets.all(inset),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(
                      l10n.settingsPrivacyHeading,
                      style: tokens.typography.heading2.copyWith(
                        color: colors.textPrimary,
                      ),
                    ),
                  ),
                ),
                IconButton(
                  tooltip: l10n.settingsPrivacyClose,
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            SizedBox(height: space.space2),
            Text(
              l10n.settingsPrivacyIntro,
              style: tokens.typography.body.copyWith(
                color: colors.textSecondary,
              ),
            ),
            SizedBox(height: space.space3),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: consent,
              title: Text(
                l10n.settingsPrivacyAnalyticsLabel,
                style: tokens.typography.label.copyWith(
                  color: colors.textPrimary,
                  fontWeight: FontWeight.w500,
                ),
              ),
              subtitle: Text(
                l10n.settingsPrivacyAnalyticsBody,
                style: tokens.typography.caption.copyWith(
                  color: colors.textSecondary,
                ),
              ),
              onChanged: (value) async {
                await ref
                    .read(settingsControllerProvider.notifier)
                    .setAnalyticsConsent(value);
                if (mounted) {
                  setState(() => _saved = true);
                }
              },
            ),
            if (_saved) ...[
              SizedBox(height: space.space1),
              Text(
                l10n.settingsPrivacyAnalyticsSaved,
                semanticsLabel: l10n.settingsPrivacyAnalyticsSaved,
                style: tokens.typography.caption.copyWith(
                  color: colors.sage700,
                ),
              ),
            ],
            SizedBox(height: space.space4),
            FilledButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text(l10n.settingsPrivacyClose),
            ),
          ],
        ),
      ),
    );
  }
}
