import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../settings/data/voice_format.dart';
import '../../../settings/data/voice_models.dart';
import '../../data/thread_models.dart';

/// The Screen 8 Voice indicator (FEAT-013).
///
/// It stays quieter than the disclosure banner and names the voice the owner's
/// shadow uses in this conversation. When the friendship carries an override,
/// the title says the voice is set for this friend and every adjustment below
/// comes from the override; otherwise they come from the shadow voice.
class ThreadVoiceIndicator extends StatelessWidget {
  const ThreadVoiceIndicator({
    super.key,
    required this.shadow,
    required this.voiceOverride,
  });

  final ThreadShadow shadow;
  final VoiceSettings? voiceOverride;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final voice = voiceOverride ?? shadow.voice;
    final title = voiceOverride == null
        ? l10n.threadVoiceTitle(voiceToneLabel(l10n, voice.tone))
        : l10n.threadVoiceOverride(voiceToneLabel(l10n, voice.tone));
    final summary = voiceAdjustmentSummary(l10n, voice);

    return Semantics(
      container: true,
      label: '$title. $summary',
      child: ExcludeSemantics(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.graphic_eq_rounded,
              size: sizing.iconSm,
              color: colors.textSecondary,
            ),
            SizedBox(width: spacing.space2),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: type.caption.copyWith(color: colors.textPrimary),
                  ),
                  Text(
                    summary,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
