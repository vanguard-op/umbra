import '../../../l10n/app_localizations.dart';
import 'voice_models.dart';

/// The spoken label for a voice preset (FEAT-013, Screen 18, Screen 9).
String voiceToneLabel(AppLocalizations l10n, String tone) {
  return switch (tone) {
    'warm' => l10n.toneWarm,
    'formal' => l10n.toneFormal,
    _ => l10n.tonePlain,
  };
}

String voiceFormalityLabel(AppLocalizations l10n, String formality) {
  return switch (formality) {
    'casual' => l10n.voiceFormalityCasual,
    'formal' => l10n.voiceFormalityFormal,
    _ => l10n.voiceFormalityNeutral,
  };
}

String voiceReplyLengthLabel(AppLocalizations l10n, String replyLength) {
  return switch (replyLength) {
    'brief' => l10n.voiceReplyLengthBrief,
    'detailed' => l10n.voiceReplyLengthDetailed,
    _ => l10n.voiceReplyLengthBalanced,
  };
}

String voiceEmojiUseLabel(AppLocalizations l10n, String emojiUse) {
  return switch (emojiUse) {
    'never' => l10n.voiceEmojiNever,
    'frequent' => l10n.voiceEmojiFrequent,
    _ => l10n.voiceEmojiSparing,
  };
}

String _voiceFormalitySummary(AppLocalizations l10n, String formality) {
  return switch (formality) {
    'casual' => l10n.voiceFormalitySummaryCasual,
    'formal' => l10n.voiceFormalitySummaryFormal,
    _ => l10n.voiceFormalitySummaryNeutral,
  };
}

String _voiceLengthSummary(AppLocalizations l10n, String replyLength) {
  return switch (replyLength) {
    'brief' => l10n.voiceLengthSummaryBrief,
    'detailed' => l10n.voiceLengthSummaryDetailed,
    _ => l10n.voiceLengthSummaryBalanced,
  };
}

String _voiceEmojiSummary(AppLocalizations l10n, String emojiUse) {
  return switch (emojiUse) {
    'never' => l10n.voiceEmojiSummaryNever,
    'frequent' => l10n.voiceEmojiSummaryFrequent,
    _ => l10n.voiceEmojiSummarySparing,
  };
}

/// One quiet line naming the three adjustments under a preset
/// (Screen 8 Voice indicator, Screen 9 Voice badge supporting line).
String voiceAdjustmentSummary(AppLocalizations l10n, VoiceSettings voice) {
  return [
    _voiceFormalitySummary(l10n, voice.formality),
    _voiceLengthSummary(l10n, voice.replyLength),
    _voiceEmojiSummary(l10n, voice.emojiUse),
  ].join(' · ');
}

/// The written sample reply FEAT-013 calls the static example.
///
/// Every one of the four choices changes what it reads, so a changed setting
/// updates the preview even when the model did not answer. The screen labels
/// it as written, never as generated.
String composeVoiceSample(AppLocalizations l10n, VoiceSettings voice) {
  final opener = switch (voice.tone) {
    'warm' => l10n.voiceSampleWarmOpener,
    'formal' => l10n.voiceSampleFormalOpener,
    _ => l10n.voiceSamplePlainOpener,
  };
  final (next, extra) = switch (voice.formality) {
    'casual' => (l10n.voiceSampleCasualNext, l10n.voiceSampleCasualExtra),
    'formal' => (l10n.voiceSampleFormalNext, l10n.voiceSampleFormalExtra),
    _ => (l10n.voiceSampleNeutralNext, l10n.voiceSampleNeutralExtra),
  };

  final sentences = <String>[opener];
  if (voice.replyLength != 'brief') {
    sentences.add(next);
  }
  if (voice.replyLength == 'detailed') {
    sentences.add(extra);
  }

  if (voice.emojiUse == 'sparing') {
    final last = sentences.length - 1;
    sentences[last] = '${sentences[last]} ${l10n.voiceSampleEmojiSparing}';
  } else if (voice.emojiUse == 'frequent') {
    // Frequent allows up to three emoji; the sample uses two so it never reads
    // as decoration.
    sentences[0] = '${sentences[0]} ${l10n.voiceSampleEmojiSparing}';
    final last = sentences.length - 1;
    sentences[last] = '${sentences[last]} ${l10n.voiceSampleEmojiFrequent}';
  }
  return sentences.join(' ');
}
