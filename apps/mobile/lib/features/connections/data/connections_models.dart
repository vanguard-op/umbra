/// The Screen 14 projections of the C-001 Connection entity (FEAT-006).
///
/// `tokenRef` never reaches the client, so the model is exactly the declared
/// `ConnectionView`; `scopes` stays the contract's space-separated string and
/// the presentation layer splits it for display.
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

DateTime? _optionalDate(Object? value, String field) {
  if (value == null) {
    return null;
  }
  return _requireDate(value, field);
}

/// One linked external account grant (`ConnectionView`, C-001).
class ConnectionView {
  const ConnectionView({
    required this.id,
    required this.userId,
    required this.provider,
    required this.scopes,
    required this.status,
    required this.connectedAt,
    this.revokedAt,
  });

  final String id;
  final String userId;
  final String provider;
  final String scopes;
  final String status;
  final DateTime connectedAt;
  final DateTime? revokedAt;

  bool get isActive => status == 'active';

  /// A grant the provider no longer accepts; the card offers Reconnect.
  bool get needsReconnect => status == 'revoked' || status == 'error';

  List<String> get scopeList => [
    for (final scope in scopes.split(RegExp(r'\s+')))
      if (scope.isNotEmpty) scope,
  ];

  factory ConnectionView.fromJson(Map<String, Object?> json) {
    final revokedAt = json['revokedAt'];
    return ConnectionView(
      id: _requireString(json['id'], 'id'),
      userId: _requireString(json['userId'], 'userId'),
      provider: _requireString(json['provider'], 'provider'),
      scopes: _requireString(json['scopes'], 'scopes'),
      status: _requireString(json['status'], 'status'),
      connectedAt: _requireDate(json['connectedAt'], 'connectedAt'),
      revokedAt: _optionalDate(revokedAt, 'revokedAt'),
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'userId': userId,
    'provider': provider,
    'scopes': scopes,
    'status': status,
    'connectedAt': connectedAt.toUtc().toIso8601String(),
    if (revokedAt != null) 'revokedAt': revokedAt!.toUtc().toIso8601String(),
  };

  ConnectionView revoked({required DateTime at}) {
    return ConnectionView(
      id: id,
      userId: userId,
      provider: provider,
      scopes: scopes,
      status: 'revoked',
      connectedAt: connectedAt,
      revokedAt: at,
    );
  }
}

/// A cursor page of grants (`ConnectionPage`, C-001).
class ConnectionPage {
  const ConnectionPage({required this.items, this.nextCursor});

  final List<ConnectionView> items;
  final String? nextCursor;

  factory ConnectionPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return ConnectionPage(
      items: [
        for (final item in items)
          if (item is Map)
            ConnectionView.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            )
          else
            throw const FormatException('a connection item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }
}

/// The provider consent URL the client opens (`ConnectionAuthorization`,
/// C-001). Transport-only: it is never cached or logged.
class ConnectionAuthorization {
  const ConnectionAuthorization({
    required this.authorizationUrl,
    required this.expiresAt,
  });

  final String authorizationUrl;
  final DateTime expiresAt;

  factory ConnectionAuthorization.fromJson(Map<String, Object?> json) {
    return ConnectionAuthorization(
      authorizationUrl: _requireString(
        json['authorizationUrl'],
        'authorizationUrl',
      ),
      expiresAt: _requireDate(json['expiresAt'], 'expiresAt'),
    );
  }
}
