import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The standing disclosure that shadows are speaking and who they represent
/// (Screen 8 Disclosure banner; FEAT-009).
class ThreadDisclosureBanner extends StatelessWidget {
  const ThreadDisclosureBanner({
    super.key,
    required this.title,
    required this.body,
  });

  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      container: true,
      label: '$title. $body',
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: colors.dusk100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.record_voice_over_outlined,
                size: sizing.iconMd,
                color: colors.dusk700,
              ),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: type.label.copyWith(color: colors.dusk700),
                    ),
                    SizedBox(height: spacing.space1),
                    Text(
                      body,
                      style: type.caption.copyWith(color: colors.textPrimary),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// The empty-history prompt that sits under the disclosure (Screen 8 Empty).
class ThreadEmptyPrompt extends StatelessWidget {
  const ThreadEmptyPrompt({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    return Padding(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space5,
        vertical: spacing.space6,
      ),
      child: Column(
        children: [
          Text(
            l10n.threadEmptyTitle,
            textAlign: TextAlign.center,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space2),
          Text(
            l10n.threadEmptyBody,
            textAlign: TextAlign.center,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}
