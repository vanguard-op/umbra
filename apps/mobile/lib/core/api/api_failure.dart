/// Typed failures returned by the C-001 client.
///
/// Screens never receive a raw exception or an unparsed JSON map; every
/// failed request reaches a controller as an [ApiFailure] wrapped in an
/// [ApiException] (C-001 errors, NFR-018).
sealed class ApiFailure {
  const ApiFailure({this.detail, this.correlationId, this.statusCode});

  /// Human-readable explanation from the problem body, when the server sent one.
  final String? detail;

  /// Request correlation identifier from the problem body or response header.
  final String? correlationId;

  /// HTTP status code, when a response was received.
  final int? statusCode;

  @override
  String toString() => '$runtimeType(statusCode: $statusCode, detail: $detail)';
}

/// The request never reached the API (offline, DNS, timeout, or socket error).
final class NetworkFailure extends ApiFailure {
  const NetworkFailure({super.detail, super.correlationId, super.statusCode});
}

/// The build has no API base URL, so no request can be sent.
final class ConfigurationFailure extends ApiFailure {
  const ConfigurationFailure({super.detail});
}

/// Missing, expired, or invalid access token after the refresh attempt.
final class UnauthorizedFailure extends ApiFailure {
  const UnauthorizedFailure({
    super.detail,
    super.correlationId,
    super.statusCode,
  });
}

/// The caller may not read or write the resource (C-001 403).
final class ForbiddenFailure extends ApiFailure {
  const ForbiddenFailure({super.detail, super.correlationId, super.statusCode});
}

/// The resource is absent or not visible to the caller (C-001 404).
final class NotFoundFailure extends ApiFailure {
  const NotFoundFailure({super.detail, super.correlationId, super.statusCode});
}

/// A state conflict, duplicate request, or idempotency-key reuse (C-001 409).
final class ConflictFailure extends ApiFailure {
  const ConflictFailure({super.detail, super.correlationId, super.statusCode});
}

/// A field value was rejected by the declared constraints (C-001 400/422).
final class ValidationFailure extends ApiFailure {
  const ValidationFailure({
    super.detail,
    super.correlationId,
    super.statusCode,
    this.fields = const {},
  });

  /// Field name to the messages the server attached to it.
  final Map<String, List<String>> fields;
}

/// The caller exceeded a rate limit; [retryAfter] comes from the response.
final class RateLimitedFailure extends ApiFailure {
  const RateLimitedFailure({
    super.detail,
    super.correlationId,
    super.statusCode,
    this.retryAfter,
  });

  final Duration? retryAfter;
}

/// The server failed (C-001 500/503).
final class ServerFailure extends ApiFailure {
  const ServerFailure({super.detail, super.correlationId, super.statusCode});
}

/// The response body did not match the contract shape.
final class MalformedResponseFailure extends ApiFailure {
  const MalformedResponseFailure({
    super.detail,
    super.correlationId,
    super.statusCode,
  });
}

/// A typed wrapper so callers catch failures without catching every exception.
class ApiException implements Exception {
  const ApiException(this.failure);

  final ApiFailure failure;

  @override
  String toString() => 'ApiException($failure)';
}
