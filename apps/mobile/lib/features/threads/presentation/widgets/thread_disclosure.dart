import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The standing disclosure that shadows are speaking and who they represent
/// (Screen 8 Disclosure banner; FEAT-009).
///
/// It is a compact strip rather than a card, so the latest message and the
/// control that follows it keep the first view.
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
          borderRadius: BorderRadius.circular(UmbraRadii.sm),
        ),
        child: Padding(
          padding: EdgeInsets.symmetric(
            horizontal: spacing.space3,
            vertical: spacing.space2,
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.record_voice_over_outlined,
                size: sizing.iconSm,
                color: colors.dusk700,
              ),
              SizedBox(width: spacing.space2),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(color: colors.dusk700),
                    ),
                    Text(
                      body,
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: type.caption.copyWith(color: colors.textSecondary),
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

/// The empty-history prompt that sits above the composer (Screen 8 Empty).
///
/// It is a concise invitation, not a page of its own, so an empty or paused
/// thread still reads as a chat.
class ThreadEmptyPrompt extends StatelessWidget {
  const ThreadEmptyPrompt({super.key, this.session = false});

  /// A session starts with the owner, so its prompt invites the intent; a
  /// friend thread opens with the shadow's request (Screen 8 Empty).
  final bool session;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    return Padding(
      padding: EdgeInsets.symmetric(
        horizontal: spacing.space4,
        vertical: spacing.space5,
      ),
      child: Column(
        children: [
          Icon(
            Icons.chat_bubble_outline,
            size: sizing.iconLg,
            color: colors.textSecondary,
          ),
          SizedBox(height: spacing.space2),
          Text(
            l10n.threadEmptyTitle,
            textAlign: TextAlign.center,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            session ? l10n.threadSessionEmptyBody : l10n.threadEmptyBody,
            textAlign: TextAlign.center,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
        ],
      ),
    );
  }
}
