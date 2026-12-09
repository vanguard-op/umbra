/// The shadow voice projection FEAT-013 declares on Shadow and FriendshipVoice
/// (C-001 revision 16, Screen 18 Shadow voice section, Screen 9 Friend voice
/// sheet).
///
/// The four values always travel together: a save applies every choice or
/// nothing, and the two resources share the same value sets. The defaults match
/// `docs/Umbra/schema.md`: plain tone, neutral formality, balanced replies, and
/// sparing emoji.
library;

/// The tones a voice preset may take (Shadow.tone, FriendshipVoice.tone).
const List<String> voiceTones = ['plain', 'warm', 'formal'];

/// The formality values a voice may take.
const List<String> voiceFormalities = ['casual', 'neutral', 'formal'];

/// The reply-length values a voice may take.
const List<String> voiceReplyLengths = ['brief', 'balanced', 'detailed'];

/// The emoji-use values a voice may take.
const List<String> voiceEmojiUses = ['never', 'sparing', 'frequent'];

String _requireValue(Object? value, String field, List<String> allowed) {
  if (value is String && allowed.contains(value)) {
    return value;
  }
  throw FormatException('$field is not a declared voice value.');
}

/// One shadow voice: a tone preset plus the three adjustments
/// (FEAT-013, C-001 revision 16).
class VoiceSettings {
  const VoiceSettings({
    required this.tone,
    required this.formality,
    required this.replyLength,
    required this.emojiUse,
  });

  /// The values schema.md declares for an owner who never changed the voice.
  static const defaults = VoiceSettings(
    tone: 'plain',
    formality: 'neutral',
    replyLength: 'balanced',
    emojiUse: 'sparing',
  );

  final String tone;
  final String formality;
  final String replyLength;
  final String emojiUse;

  /// Reads the four fields from a Shadow or FriendshipVoice projection.
  factory VoiceSettings.fromJson(Map<String, Object?> json) {
    return VoiceSettings(
      tone: _requireValue(json['tone'], 'tone', voiceTones),
      formality: _requireValue(
        json['formality'],
        'formality',
        voiceFormalities,
      ),
      replyLength: _requireValue(
        json['replyLength'],
        'replyLength',
        voiceReplyLengths,
      ),
      emojiUse: _requireValue(json['emojiUse'], 'emojiUse', voiceEmojiUses),
    );
  }

  Map<String, Object?> toJson() => {
    'tone': tone,
    'formality': formality,
    'replyLength': replyLength,
    'emojiUse': emojiUse,
  };

  /// The body a friendship voice PUT carries: the same four fields, every one
  /// required because PUT replaces the override.
  Map<String, Object?> toPutJson() => toJson();

  VoiceSettings copyWith({
    String? tone,
    String? formality,
    String? replyLength,
    String? emojiUse,
  }) {
    return VoiceSettings(
      tone: tone ?? this.tone,
      formality: formality ?? this.formality,
      replyLength: replyLength ?? this.replyLength,
      emojiUse: emojiUse ?? this.emojiUse,
    );
  }

  @override
  bool operator ==(Object other) =>
      other is VoiceSettings &&
      other.tone == tone &&
      other.formality == formality &&
      other.replyLength == replyLength &&
      other.emojiUse == emojiUse;

  @override
  int get hashCode => Object.hash(tone, formality, replyLength, emojiUse);
}

/// One generated or written sample reply (`PreviewShadowResponse`, C-001).
///
/// `generated` is false when the model could not answer, so the screen shows a
/// written example and says it was not generated (FEAT-013).
class VoicePreview {
  const VoicePreview({required this.text, required this.generated});

  final String text;
  final bool generated;

  /// True when the reply may be presented as the model's sample.
  bool get usable => generated && text.trim().isNotEmpty;

  factory VoicePreview.fromJson(Map<String, Object?> json) {
    final text = json['text'];
    final generated = json['generated'];
    if (text is! String || generated is! bool) {
      throw const FormatException(
        'A preview is missing its text or generated flag.',
      );
    }
    return VoicePreview(text: text, generated: generated);
  }
}
