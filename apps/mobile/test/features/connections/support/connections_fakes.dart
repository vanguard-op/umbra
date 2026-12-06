import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/connections/data/connections_api.dart';
import 'package:umbra/features/connections/data/connections_cache.dart';
import 'package:umbra/features/connections/data/connections_models.dart';
import 'package:umbra/features/connections/data/connections_providers.dart';

ConnectionView connectionGrant({
  String id = 'connection-1',
  String provider = 'google',
  String scopes = 'https://www.googleapis.com/auth/gmail.send '
      'https://www.googleapis.com/auth/calendar.events',
  String status = 'active',
  DateTime? connectedAt,
  DateTime? revokedAt,
}) {
  return ConnectionView(
    id: id,
    userId: 'user-1',
    provider: provider,
    scopes: scopes,
    status: status,
    connectedAt: connectedAt ?? DateTime.utc(2026, 11, 20, 9),
    revokedAt: revokedAt,
  );
}

/// A scripted C-001 connections API with no network.
class FakeConnectionsApi implements ConnectionsApi {
  FakeConnectionsApi({
    List<ConnectionView>? connections,
    this.listFailure,
    this.authorizeFailure,
    this.revokeFailure,
    this.authorizationUrl = 'https://accounts.example.com/consent',
  }) : connections = connections ?? const [];

  List<ConnectionView> connections;
  ApiFailure? listFailure;
  ApiFailure? authorizeFailure;
  ApiFailure? revokeFailure;
  String authorizationUrl;

  int listCalls = 0;
  int authorizeCalls = 0;
  int revokeCalls = 0;
  String? lastProvider;
  String? lastRevokedId;

  @override
  Future<ConnectionPage> listConnections({
    String? cursor,
    int limit = 100,
  }) async {
    listCalls++;
    if (listFailure != null) {
      throw ApiException(listFailure!);
    }
    return ConnectionPage(items: connections, nextCursor: null);
  }

  @override
  Future<ConnectionAuthorization> createAuthorization(String provider) async {
    authorizeCalls++;
    lastProvider = provider;
    if (authorizeFailure != null) {
      throw ApiException(authorizeFailure!);
    }
    return ConnectionAuthorization(
      authorizationUrl: authorizationUrl,
      expiresAt: DateTime.utc(2026, 12, 5, 13),
    );
  }

  @override
  Future<void> revokeConnection(String connectionId) async {
    revokeCalls++;
    lastRevokedId = connectionId;
    if (revokeFailure != null) {
      throw ApiException(revokeFailure!);
    }
  }
}

class FakeConnectionsCache implements ConnectionsCache {
  FakeConnectionsCache({this.connections});

  List<ConnectionView>? connections;
  int writes = 0;

  @override
  Future<List<ConnectionView>?> readConnections() async => connections;

  @override
  Future<void> writeConnections(List<ConnectionView> connections) async {
    this.connections = List.of(connections);
    writes++;
  }
}

class FakeBrowserLauncher implements ExternalBrowserLauncher {
  FakeBrowserLauncher({this.opens = true});

  bool opens;
  final List<String> opened = [];

  @override
  Future<bool> open(String url) async {
    opened.add(url);
    return opens;
  }
}
