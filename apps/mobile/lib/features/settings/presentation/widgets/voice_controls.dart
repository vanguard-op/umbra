import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/voice_format.dart';
import '../../data/voice_models.dart';
import 'settings_choice_pill.dart';

/// The four voice choices FEAT-013 declares: preset, formality, reply length,
/// and emoji use.
///
/// Screen 18 and the Screen 9 Friend voice sheet share it, so the two surfaces
/// offer the same values in the same order. The control only reports a
/// selection; the owning screen decides when to preview and save.
class VoiceControls extends StatelessWidget {
  const VoiceControls({
    super.key,
    required this.voice,
    required this.onChanged,
    this.enabled = true,
  });

  final VoiceSettings voice;
  final ValueChanged<VoiceSettings> onChanged;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _ChoiceGroup(
          label: l10n.settingsVoicePresetLabel,
          values: voiceTones,
          selected: voice.tone,
          labelFor: (value) => voiceToneLabel(l10n, value),
          enabled: enabled,
          onSelected: (value) => onChanged(voice.copyWith(tone: value)),
        ),
        SizedBox(height: spacing.space4),
        _ChoiceGroup(
          label: l10n.settingsVoiceFormalityLabel,
          values: voiceFormalities,
          selected: voice.formality,
          labelFor: (value) => voiceFormalityLabel(l10n, value),
          enabled: enabled,
          onSelected: (value) => onChanged(voice.copyWith(formality: value)),
        ),
        SizedBox(height: spacing.space4),
        _ChoiceGroup(
          label: l10n.settingsVoiceReplyLengthLabel,
          values: voiceReplyLengths,
          selected: voice.replyLength,
          labelFor: (value) => voiceReplyLengthLabel(l10n, value),
          enabled: enabled,
          onSelected: (value) => onChanged(voice.copyWith(replyLength: value)),
        ),
        SizedBox(height: spacing.space4),
        _ChoiceGroup(
          label: l10n.settingsVoiceEmojiLabel,
          values: voiceEmojiUses,
          selected: voice.emojiUse,
          labelFor: (value) => voiceEmojiUseLabel(l10n, value),
          enabled: enabled,
          onSelected: (value) => onChanged(voice.copyWith(emojiUse: value)),
        ),
      ],
    );
  }
}

class _ChoiceGroup extends StatelessWidget {
  const _ChoiceGroup({
    required this.label,
    required this.values,
    required this.selected,
    required this.labelFor,
    required this.enabled,
    required this.onSelected,
  });

  final String label;
  final List<String> values;
  final String selected;
  final String Function(String value) labelFor;
  final bool enabled;
  final ValueChanged<String> onSelected;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: type.label.copyWith(color: colors.textSecondary)),
        SizedBox(height: spacing.space2),
        Wrap(
          spacing: spacing.space2,
          runSpacing: spacing.space2,
          children: [
            for (final value in values)
              SettingsChoicePill(
                label: labelFor(value),
                selected: selected == value,
                onTap: enabled ? () => onSelected(value) : null,
              ),
          ],
        ),
      ],
    );
  }
}

/// What the preview container is showing.
@immutable
class VoicePreviewState {
  const VoicePreviewState.loading()
    : loading = true,
      text = '',
      generated = false;

  const VoicePreviewState.ready({required this.text, required this.generated})
    : loading = false;

  final bool loading;
  final String text;
  final bool generated;
}

/// The sample reply of the selected voice (Screen 18 Voice preview, Screen 9
/// Voice preview).
///
/// It always shows a sample: the generated reply when the model answered, or
/// the written example composed from the selected choices with the declared
/// note that it is not generated (FEAT-013).
class VoicePreviewCard extends StatelessWidget {
  const VoicePreviewCard({super.key, required this.state});

  final VoicePreviewState state;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        border: Border.all(color: colors.border),
      ),
      child: Padding(
        padding: EdgeInsets.all(spacing.space3),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              l10n.settingsVoicePreviewHeading,
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            SizedBox(height: spacing.space2),
            if (state.loading) ...[
              Semantics(
                container: true,
                label: l10n.settingsVoicePreviewGenerating,
                child: ExcludeSemantics(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      UmbraSkeleton(height: spacing.space3),
                      SizedBox(height: spacing.space2),
                      FractionallySizedBox(
                        widthFactor: 0.8,
                        alignment: Alignment.centerLeft,
                        child: UmbraSkeleton(height: spacing.space3),
                      ),
                    ],
                  ),
                ),
              ),
            ] else ...[
              Semantics(
                container: true,
                liveRegion: true,
                child: Text(
                  state.text,
                  style: type.body.copyWith(color: colors.textPrimary),
                ),
              ),
              if (!state.generated) ...[
                SizedBox(height: spacing.space2),
                Text(
                  l10n.settingsVoicePreviewStatic,
                  style: type.caption.copyWith(color: colors.textSecondary),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }
}
