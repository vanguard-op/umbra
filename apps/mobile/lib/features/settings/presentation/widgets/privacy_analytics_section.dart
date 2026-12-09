import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../controllers/privacy_controller.dart';

/// The device-local analytics choice that used to sit in Screen 18's privacy
/// sheet. It stays on the privacy screen so the consent remains reachable
/// after Settings' Privacy link opens Screen 24
/// (`docs/Umbra/analytics.md` consent gating).
class PrivacyAnalyticsSection extends ConsumerStatefulWidget {
  const PrivacyAnalyticsSection({super.key});

  @override
  ConsumerState<PrivacyAnalyticsSection> createState() =>
      _PrivacyAnalyticsSectionState();
}

class _PrivacyAnalyticsSectionState
    extends ConsumerState<PrivacyAnalyticsSection> {
  bool _saved = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final consent =
        ref.watch(privacyControllerProvider).asData?.value.analyticsConsent ??
        false;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.privacyAnalyticsHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space2),
          // The switch must sit on a Material ancestor for its ink and track
          // to paint over the surface plane.
          Material(
            type: MaterialType.transparency,
            child: SwitchListTile.adaptive(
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
                    .read(privacyControllerProvider.notifier)
                    .setAnalyticsConsent(value);
                if (mounted) {
                  setState(() => _saved = true);
                }
              },
            ),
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
      ),
    );
  }
}
