import 'api_failure.dart';

/// RFC 9457 problem details with the C-001 correlation envelope.
class ApiProblem {
  const ApiProblem({
    this.type,
    this.title,
    this.status,
    this.detail,
    this.instance,
    this.correlationId,
    this.retryAfter,
    this.fields = const {},
  });

  final String? type;
  final String? title;
  final int? status;
  final String? detail;
  final String? instance;
  final String? correlationId;
  final Duration? retryAfter;
  final Map<String, List<String>> fields;

  /// Reads the members C-001 declares, tolerating absent optional members and
  /// both the standard `correlationId` and the legacy `correlation_id` spelling.
  static ApiProblem fromJson(
    Map<String, Object?> json, {
    int? status,
    Duration? retryAfter,
  }) {
    return ApiProblem(
      type: _string(json['type']),
      title: _string(json['title']),
      status: json['status'] is int ? json['status'] as int : status,
      detail: _string(json['detail']),
      instance: _string(json['instance']),
      correlationId:
          _string(json['correlationId']) ?? _string(json['correlation_id']),
      retryAfter: retryAfter,
      fields: _fields(json['errors']),
    );
  }

  static String? _string(Object? value) =>
      value is String && value.isNotEmpty ? value : null;

  static Map<String, List<String>> _fields(Object? value) {
    if (value is! Map) {
      return const {};
    }
    final fields = <String, List<String>>{};
    for (final entry in value.entries) {
      final key = entry.key;
      final messages = entry.value;
      if (key is! String) {
        continue;
      }
      if (messages is String) {
        fields[key] = [messages];
      } else if (messages is List) {
        fields[key] = messages.whereType<String>().toList(growable: false);
      }
    }
    return fields;
  }
}

/// Maps a received status code and problem body to the typed failure a
/// controller can branch on (C-001 errors).
ApiFailure failureForStatus(
  int status, {
  ApiProblem? problem,
  String? correlationId,
  Duration? retryAfter,
}) {
  final detail = problem?.detail ?? problem?.title;
  final correlation = problem?.correlationId ?? correlationId;
  switch (status) {
    case 401:
      return UnauthorizedFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
      );
    case 403:
      return ForbiddenFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
      );
    case 404:
      return NotFoundFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
      );
    case 409:
      return ConflictFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
      );
    case 400:
    case 422:
      return ValidationFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
        fields: problem?.fields ?? const {},
      );
    case 429:
      return RateLimitedFailure(
        detail: detail,
        correlationId: correlation,
        statusCode: status,
        retryAfter: problem?.retryAfter ?? retryAfter,
      );
    default:
      if (status >= 500) {
        return ServerFailure(
          detail: detail,
          correlationId: correlation,
          statusCode: status,
        );
      }
      return MalformedResponseFailure(
        detail: detail ?? 'The server returned an unexpected response.',
        correlationId: correlation,
        statusCode: status,
      );
  }
}
