// ignore_for_file: prefer_initializing_formals

import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:uuid/uuid.dart';

import '../config/app_config.dart';
import '../storage/session_store.dart';
import 'api_failure.dart';
import 'api_models.dart';
import 'api_problem.dart';

/// The one door between the Flutter client and the C-001 API.
///
/// It attaches the bearer token, sends a correlation identifier on every
/// request, decodes JSON into contract-shaped values, refreshes an expired
/// access token once and replays the request, and returns typed [ApiFailure]s
/// to its callers. Widgets never receive an exception or a raw JSON map.
class ApiClient {
  ApiClient({
    required http.Client httpClient,
    required AppConfig config,
    required SessionStore sessionStore,
    Uuid? uuid,
  }) : _httpClient = httpClient,
       _config = config,
       _sessionStore = sessionStore,
       _uuid = uuid ?? const Uuid();

  static const _requestTimeout = Duration(seconds: 30);

  final http.Client _httpClient;
  final AppConfig _config;
  final SessionStore _sessionStore;
  final Uuid _uuid;

  Future<bool>? _refreshInFlight;

  Uri _resolve(String path, Map<String, String>? query) {
    final base = _config.apiBaseUrl.trim();
    if (base.isEmpty) {
      throw const ApiException(
        ConfigurationFailure(
          detail: 'The API base URL is not configured for this build.',
        ),
      );
    }
    final normalized = base.endsWith('/')
        ? base.substring(0, base.length - 1)
        : base;
    final relative = path.startsWith('/') ? path : '/$path';
    final uri = Uri.tryParse('$normalized$relative');
    if (uri == null || !uri.hasScheme || uri.host.isEmpty) {
      throw const ApiException(
        ConfigurationFailure(
          detail: 'The API base URL is not a valid absolute URL.',
        ),
      );
    }
    return query == null || query.isEmpty
        ? uri
        : uri.replace(queryParameters: query);
  }

  /// Sends one request. [authenticated] is false only for the public auth
  /// operations C-001 declares, so a stale token never blocks sign-in.
  Future<Object?> send({
    required String method,
    required String path,
    Object? body,
    Map<String, String>? query,
    String? idempotencyKey,
    bool authenticated = true,
    bool refreshOnUnauthorized = true,
  }) async {
    final uri = _resolve(path, query);
    final correlationId = _uuid.v4();
    var retried = false;

    while (true) {
      final headers = <String, String>{
        'Accept': 'application/json',
        'X-Correlation-Id': correlationId,
        'Content-Type': ?_contentType(body),
        'Idempotency-Key': ?idempotencyKey,
      };
      final tokens = _sessionStore.current;
      if (authenticated && tokens != null) {
        headers['Authorization'] = 'Bearer ${tokens.accessToken}';
      }

      http.Response response;
      try {
        final request = http.Request(method, uri)..headers.addAll(headers);
        if (body != null) {
          request.body = jsonEncode(body);
        }
        final streamed = await _httpClient
            .send(request)
            .timeout(_requestTimeout);
        response = await http.Response.fromStream(streamed)
            .timeout(_requestTimeout);
      } on TimeoutException {
        throw ApiException(
          NetworkFailure(
            detail: 'The request timed out.',
            correlationId: correlationId,
          ),
        );
      } on SocketException {
        throw ApiException(
          NetworkFailure(
            detail: 'The device could not reach the API.',
            correlationId: correlationId,
          ),
        );
      } on http.ClientException catch (error) {
        throw ApiException(
          NetworkFailure(detail: error.message, correlationId: correlationId),
        );
      } on HandshakeException {
        throw ApiException(
          NetworkFailure(
            detail: 'The secure connection to the API failed.',
            correlationId: correlationId,
          ),
        );
      }

      if (response.statusCode == 401 &&
          authenticated &&
          refreshOnUnauthorized &&
          !retried &&
          !path.endsWith('/auth/refresh') &&
          !path.endsWith('/auth/sign-out')) {
        retried = true;
        final refreshed = await refreshTokens();
        if (refreshed) {
          continue;
        }
        throw ApiException(
          UnauthorizedFailure(
            detail: 'The session expired and could not be renewed.',
            correlationId: _correlationFrom(response) ?? correlationId,
            statusCode: response.statusCode,
          ),
        );
      }

      return _decode(response, correlationId);
    }
  }

  Future<Map<String, Object?>> getJson(
    String path, {
    Map<String, String>? query,
    bool authenticated = true,
  }) async => asObjectMap(
    await send(
      method: 'GET',
      path: path,
      query: query,
      authenticated: authenticated,
    ),
  );

  Future<Map<String, Object?>> postJson(
    String path, {
    Object? body,
    String? idempotencyKey,
    bool authenticated = true,
    bool refreshOnUnauthorized = true,
  }) async => asObjectMap(
    await send(
      method: 'POST',
      path: path,
      body: body,
      idempotencyKey: idempotencyKey,
      authenticated: authenticated,
      refreshOnUnauthorized: refreshOnUnauthorized,
    ),
  );

  Future<Map<String, Object?>> patchJson(
    String path, {
    required Object body,
  }) async => asObjectMap(await send(method: 'PATCH', path: path, body: body));

  Future<void> delete(String path) async {
    await send(method: 'DELETE', path: path);
  }

  /// Rotates the refresh credential and stores the new access token (NFR-019).
  ///
  /// Returns false when the refresh token is missing, rejected, or the device
  /// is offline; only a rejected credential clears the stored session.
  Future<bool> refreshTokens() {
    final existing = _refreshInFlight;
    if (existing != null) {
      return existing;
    }
    final future = _refreshTokensOnce();
    _refreshInFlight = future;
    return future.whenComplete(() => _refreshInFlight = null);
  }

  Future<bool> _refreshTokensOnce() async {
    final refreshToken = _sessionStore.current?.refreshToken;
    if (refreshToken == null) {
      return false;
    }
    try {
      final decoded = await send(
        method: 'POST',
        path: '/v1/auth/refresh',
        body: {'refreshToken': refreshToken},
        authenticated: false,
        refreshOnUnauthorized: false,
      );
      final session = Session.fromJson(asObjectMap(decoded));
      await _sessionStore.save(AuthTokens.fromSession(session));
      return true;
    } on ApiException catch (error) {
      if (error.failure is UnauthorizedFailure ||
          error.failure is ValidationFailure) {
        await _sessionStore.clear();
      }
      return false;
    }
  }

  Object? _decode(http.Response response, String fallbackCorrelationId) {
    final correlationId = _correlationFrom(response) ?? fallbackCorrelationId;
    final status = response.statusCode;
    final body = response.body;
    Object? decoded;
    if (body.isNotEmpty) {
      try {
        decoded = jsonDecode(body);
      } on FormatException {
        if (status >= 200 && status < 300) {
          throw ApiException(
            MalformedResponseFailure(
              detail: 'The API returned a body that is not JSON.',
              correlationId: correlationId,
              statusCode: status,
            ),
          );
        }
      }
    }

    if (status >= 200 && status < 300) {
      return decoded;
    }

    final problem = decoded is Map
        ? ApiProblem.fromJson(
            asObjectMap(decoded),
            status: status,
            retryAfter: _retryAfter(response),
          )
        : null;
    throw ApiException(
      failureForStatus(
        status,
        problem: problem,
        correlationId: correlationId,
        retryAfter: _retryAfter(response),
      ),
    );
  }

  static String? _contentType(Object? body) =>
      body == null ? null : 'application/json';

  String? _correlationFrom(http.Response response) {
    final header = response.headers['x-correlation-id'];
    return header == null || header.isEmpty ? null : header;
  }

  Duration? _retryAfter(http.Response response) {
    final raw = response.headers['retry-after'];
    final seconds = raw == null ? null : int.tryParse(raw);
    return seconds == null ? null : Duration(seconds: seconds);
  }
}

/// Narrows a decoded C-001 object, reporting a contract breach as a typed
/// failure rather than a cast error.
Map<String, Object?> asObjectMap(Object? value) {
  if (value is Map<String, Object?>) {
    return value;
  }
  if (value is Map) {
    return value.map((key, value) => MapEntry(key.toString(), value));
  }
  throw const ApiException(
    MalformedResponseFailure(
      detail: 'The API returned a JSON value where an object was expected.',
    ),
  );
}

/// Narrows a decoded C-001 list, reporting a contract breach as a typed failure.
List<Object?> asObjectList(Object? value) {
  if (value is List) {
    return value;
  }
  throw const ApiException(
    MalformedResponseFailure(
      detail: 'The API returned a JSON value where a list was expected.',
    ),
  );
}
