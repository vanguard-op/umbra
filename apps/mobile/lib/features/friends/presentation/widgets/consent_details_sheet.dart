import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';

/// Opens the consent disclosure Sheet on Screen 10 (and the same wording a
/// recipient reads before deciding).
///
/// The sheet is the one place that says what a shadow may ask, what it will not
/// do, and how to stop it; the screen trigger never paraphrases it.
Future<void> showConsentDetailsSheet(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    builder: (context) => const _ConsentDetailsSheet(),
  );
}

class _ConsentDetailsSheet extends StatelessWidget {
  const _ConsentDetailsSheet();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;
    final bulletGap = space.space2;

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: space.space8 * 10),
        child: SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(
            space.space5,
            space.space2,
            space.space5,
            space.space5,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Semantics(
                header: true,
                child: Text(
                  l10n.consentDetailsTitle,
                  style: type.heading1.copyWith(color: colors.textPrimary),
                ),
              ),
              SizedBox(height: space.space3),
              Text(
                l10n.consentDetailsIntro,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: space.space5),
              _SectionHeading(text: l10n.consentDetailsAllowedHeading),
              SizedBox(height: space.space2),
              for (final item in [
                l10n.consentDetailsAllowedPlans,
                l10n.consentDetailsAllowedPreferences,
                l10n.consentDetailsAllowedUpdates,
              ])
                Padding(
                  padding: EdgeInsets.only(bottom: bulletGap),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: EdgeInsets.only(top: bulletGap),
                        child: Icon(
                          Icons.circle,
                          size: space.space1,
                          color: colors.dusk500,
                        ),
                      ),
                      SizedBox(width: space.space3),
                      Expanded(
                        child: Text(
                          item,
                          style: type.body.copyWith(
                            color: colors.textSecondary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              SizedBox(height: space.space3),
              _SectionHeading(text: l10n.consentDetailsLimitsHeading),
              SizedBox(height: space.space2),
              Text(
                l10n.consentDetailsLimits,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: space.space5),
              _SectionHeading(text: l10n.consentDetailsStopHeading),
              SizedBox(height: space.space2),
              Text(
                l10n.consentDetailsStop,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: space.space6),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton(
                  onPressed: () => Navigator.of(context).pop(),
                  child: Text(l10n.consentDetailsClose),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SectionHeading extends StatelessWidget {
  const _SectionHeading({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return Semantics(
      header: true,
      child: Text(
        text,
        style: tokens.typography.label.copyWith(
          color: tokens.colors.textPrimary,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}
