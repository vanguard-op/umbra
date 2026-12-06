import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/settings_controller.dart';

/// The Screen 18 privacy and data sheet.
///
/// The only control here is the device-local analytics choice; its write goes
/// through [SettingsController], so the shared telemetry client and the cache
/// stay the single source (`docs/Umbra/analytics.md` consent gating).
abstract final class PrivacySheet {
  static Future<void> show(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<void>(
      context,
      title: l10n.settingsPrivacyHeading,
      subtitle: l10n.settingsPrivacyIntro,
      child: const _PrivacyBody(),
      actions: [
        Builder(
          builder: (context) => UmbraButton(
            label: l10n.settingsPrivacyClose,
            variant: UmbraButtonVariant.ghost,
            onPressed: () => Navigator.of(context).pop(),
          ),
        ),
      ],
    );
  }
}

class _PrivacyBody extends ConsumerStatefulWidget {
  const _PrivacyBody();

  @override
  ConsumerState<_PrivacyBody> createState() => _PrivacyBodyState();
}

class _PrivacyBodyState extends ConsumerState<_PrivacyBody> {
  bool _saved = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final consent =
        ref.watch(settingsControllerProvider).asData?.value.analyticsConsent ??
        false;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SwitchListTile.adaptive(
          contentPadding: EdgeInsets.zero,
          title: Text(
            l10n.settingsPrivacyAnalyticsLabel,
            style: type.bodyLg.copyWith(color: colors.textPrimary),
          ),
          subtitle: Padding(
            padding: EdgeInsets.only(top: spacing.space1),
            child: Text(
              l10n.settingsPrivacyAnalyticsBody,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          value: consent,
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
          SizedBox(height: spacing.space3),
          UmbraInlineNotice(
            message: l10n.settingsPrivacyAnalyticsSaved,
            tone: UmbraNoticeTone.success,
            liveRegion: true,
          ),
        ],
      ],
    );
  }
}
