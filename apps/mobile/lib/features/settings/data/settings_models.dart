/// The Screen 18 notification and device projections (C-001).
///
/// These are plain immutable values rather than generated types: the settings
/// models are small, and the contract shapes are fixed by
/// `.contracts/schemas/NotificationPreference.json` and the
/// `PasskeyCredentialView` / `PasskeyCredentialPage` components.
library;

DateTime _requireDate(Object? value, String field) {
  if (value is String) {
    final parsed = DateTime.tryParse(value);
    if (parsed != null) {
      return parsed;
    }
  }
  throw FormatException('$field is not a valid date-time.');
}

String _requireString(Object? value, String field) {
  if (value is String) {
    return value;
  }
  throw FormatException('$field is not a string.');
}

String? _optionalString(Object? value, String field) {
  if (value == null) {
    return null;
  }
  if (value is String) {
    return value;
  }
  throw FormatException('$field is not a string.');
}

/// One owner's digest and quiet-hours settings
/// (`NotificationPreference`, C-001).
///
/// The defaults match Screen 18's Empty state: a 9:00 digest by push and no
/// quiet window, so a preference that was never saved still renders a complete
/// form.
class NotificationPreference {
  const NotificationPreference({
    required this.digestHour,
    required this.channels,
    this.quietStart,
    this.quietEnd,
  });

  /// The declared default shown when the owner has no saved preference.
  factory NotificationPreference.defaults() =>
      const NotificationPreference(digestHour: 9, channels: 'push');

  final int digestHour;
  final String channels;
  final String? quietStart;
  final String? quietEnd;

  bool get hasQuietWindow => quietStart != null && quietEnd != null;

  factory NotificationPreference.fromJson(Map<String, Object?> json) {
    final digestHour = json['digestHour'];
    if (digestHour is! num) {
      throw const FormatException('digestHour is not a number.');
    }
    final hour = digestHour.toInt();
    if (hour < 0 || hour > 23) {
      throw const FormatException('digestHour is outside 0-23.');
    }
    return NotificationPreference(
      digestHour: hour,
      channels: _requireString(json['channels'], 'channels'),
      quietStart: _optionalString(json['quietStart'], 'quietStart'),
      quietEnd: _optionalString(json['quietEnd'], 'quietEnd'),
    );
  }

  Map<String, Object?> toJson() => {
    'digestHour': digestHour,
    'channels': channels,
    if (quietStart != null) 'quietStart': quietStart,
    if (quietEnd != null) 'quietEnd': quietEnd,
  };

  NotificationPreference copyWith({
    int? digestHour,
    String? channels,
    String? quietStart,
    String? quietEnd,
    bool clearQuietWindow = false,
  }) {
    return NotificationPreference(
      digestHour: digestHour ?? this.digestHour,
      channels: channels ?? this.channels,
      quietStart: clearQuietWindow ? null : (quietStart ?? this.quietStart),
      quietEnd: clearQuietWindow ? null : (quietEnd ?? this.quietEnd),
    );
  }

  @override
  bool operator ==(Object other) =>
      other is NotificationPreference &&
      other.digestHour == digestHour &&
      other.channels == channels &&
      other.quietStart == quietStart &&
      other.quietEnd == quietEnd;

  @override
  int get hashCode => Object.hash(digestHour, channels, quietStart, quietEnd);
}

/// One registered passkey as its owner may see it (`PasskeyCredentialView`).
///
/// The credential id, public key, and signature counter are deliberately absent
/// from the contract projection, so this client never holds verification
/// material (NFR-013, NFR-019).
class PasskeyCredentialView {
  const PasskeyCredentialView({
    required this.id,
    required this.transports,
    required this.createdAt,
    required this.lastUsedAt,
  });

  final String id;
  final String transports;
  final DateTime createdAt;
  final DateTime lastUsedAt;

  /// True until the passkey first completes a sign-in; the contract reports
  /// [lastUsedAt] equal to [createdAt] in that case.
  bool get neverUsed => lastUsedAt.isAtSameMomentAs(createdAt);

  factory PasskeyCredentialView.fromJson(Map<String, Object?> json) {
    return PasskeyCredentialView(
      id: _requireString(json['id'], 'id'),
      transports: _requireString(json['transports'], 'transports'),
      createdAt: _requireDate(json['createdAt'], 'createdAt'),
      lastUsedAt: _requireDate(json['lastUsedAt'], 'lastUsedAt'),
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'transports': transports,
    'createdAt': createdAt.toUtc().toIso8601String(),
    'lastUsedAt': lastUsedAt.toUtc().toIso8601String(),
  };
}

/// One cursor page of [PasskeyCredentialView]s (`PasskeyCredentialPage`).
class PasskeyCredentialPage {
  const PasskeyCredentialPage({required this.items, this.nextCursor});

  final List<PasskeyCredentialView> items;
  final String? nextCursor;

  factory PasskeyCredentialPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return PasskeyCredentialPage(
      items: [
        for (final item in items)
          if (item is Map)
            PasskeyCredentialView.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            )
          else
            throw const FormatException('a passkey item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }
}
