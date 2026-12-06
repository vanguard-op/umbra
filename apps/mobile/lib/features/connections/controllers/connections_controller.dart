import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/connections_models.dart';
import '../data/connections_providers.dart';

/// The composed Screen 14 read and its write states (FEAT-006).
///
/// [failed] is true when the grant read failed and cached cards are on screen;
/// [offline] disables both writes. The remaining fields track one consent or
/// revocation flow so the provider card can show launching, waiting, success,
/// and failure without any business state in the widget.
class ConnectionsData {
  const ConnectionsData({
    required this.connections,
    this.failed = false,
    this.offline = false,
    this.connectingProvider,
    this.disconnectingId,
    this.authorizationErrorProvider,
    this.launchFailedProvider,
    this.revokeErrorId,
    this.requestedProvider,
    this.revokedProvider,
  });

  static const Object _unset = Object();

  final List<ConnectionView> connections;
  final bool failed;
  final bool offline;
  final String? connectingProvider;
  final String? disconnectingId;
  final String? authorizationErrorProvider;
  final String? launchFailedProvider;
  final String? revokeErrorId;
  final String? requestedProvider;
  final String? revokedProvider;

  bool get canWrite => !offline;

  /// The grant shown for a provider: the newest active grant when one exists,
  /// otherwise the newest snapshot so the card can offer Reconnect.
  ConnectionView? connectionFor(String provider) {
    final grants = [
      for (final connection in connections)
        if (connection.provider == provider) connection,
    ];
    if (grants.isEmpty) {
      return null;
    }
    grants.sort((first, second) {
      if (first.isActive != second.isActive) {
        return first.isActive ? -1 : 1;
      }
      return second.connectedAt.compareTo(first.connectedAt);
    });
    return grants.first;
  }

  ConnectionsData copyWith({
    List<ConnectionView>? connections,
    bool? failed,
    bool? offline,
    Object? connectingProvider = _unset,
    Object? disconnectingId = _unset,
    Object? authorizationErrorProvider = _unset,
    Object? launchFailedProvider = _unset,
    Object? revokeErrorId = _unset,
    Object? requestedProvider = _unset,
    Object? revokedProvider = _unset,
  }) {
    return ConnectionsData(
      connections: connections ?? this.connections,
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      connectingProvider: identical(connectingProvider, _unset)
          ? this.connectingProvider
          : connectingProvider as String?,
      disconnectingId: identical(disconnectingId, _unset)
          ? this.disconnectingId
          : disconnectingId as String?,
      authorizationErrorProvider:
          identical(authorizationErrorProvider, _unset)
          ? this.authorizationErrorProvider
          : authorizationErrorProvider as String?,
      launchFailedProvider: identical(launchFailedProvider, _unset)
          ? this.launchFailedProvider
          : launchFailedProvider as String?,
      revokeErrorId: identical(revokeErrorId, _unset)
          ? this.revokeErrorId
          : revokeErrorId as String?,
      requestedProvider: identical(requestedProvider, _unset)
          ? this.requestedProvider
          : requestedProvider as String?,
      revokedProvider: identical(revokedProvider, _unset)
          ? this.revokedProvider
          : revokedProvider as String?,
    );
  }
}

class ConnectionsController extends AsyncNotifier<ConnectionsData> {
  @override
  Future<ConnectionsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the owner changes so a second account never sees the previous
    // owner's grants.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<ConnectionsData> _load({required bool online}) async {
    final cache = ref.read(connectionsCacheProvider);
    if (!online) {
      return ConnectionsData(
        connections: await cache.readConnections() ?? const [],
        offline: true,
      );
    }
    try {
      final page = await ref.read(connectionsApiProvider).listConnections();
      await cache.writeConnections(page.items);
      return ConnectionsData(connections: page.items);
    } on ApiException {
      return ConnectionsData(
        connections: await cache.readConnections() ?? const [],
        failed: true,
      );
    }
  }

  /// Reloads the grants, for the retry control and the return from the
  /// provider's browser page.
  Future<void> refresh() async {
    final online = ref.read(isOnlineProvider) != false;
    state = const AsyncLoading();
    final next = await AsyncValue.guard(() => _load(online: online));
    if (!ref.mounted) {
      return;
    }
    state = next;
  }

  /// Starts a consent flow and opens its URL in the system browser.
  Future<void> connect(String provider) async {
    final current = state.value;
    if (current == null || !current.canWrite) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        connectingProvider: provider,
        authorizationErrorProvider: null,
        launchFailedProvider: null,
        requestedProvider: null,
        revokedProvider: null,
      ),
    );
    try {
      final authorization = await ref
          .read(connectionsApiProvider)
          .createAuthorization(provider);
      final opened = await ref
          .read(browserLauncherProvider)
          .open(authorization.authorizationUrl);
      if (!ref.mounted) {
        return;
      }
      final latest = state.value;
      if (latest == null) {
        return;
      }
      state = AsyncData(
        latest.copyWith(
          connectingProvider: null,
          launchFailedProvider: opened ? null : provider,
          requestedProvider: opened ? provider : null,
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      final latest = state.value;
      if (latest == null) {
        return;
      }
      state = AsyncData(
        latest.copyWith(
          connectingProvider: null,
          authorizationErrorProvider: provider,
          launchFailedProvider: null,
        ),
      );
    }
  }

  /// Revokes a grant. On success the card keeps its scopes but moves to the
  /// reconnect state, and the success notice names the provider.
  Future<void> revoke(ConnectionView connection) async {
    final current = state.value;
    if (current == null || !current.canWrite) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        disconnectingId: connection.id,
        revokeErrorId: null,
        revokedProvider: null,
        requestedProvider: null,
      ),
    );
    try {
      await ref.read(connectionsApiProvider).revokeConnection(connection.id);
      if (!ref.mounted) {
        return;
      }
      final latest = state.value;
      if (latest == null) {
        return;
      }
      final updated = [
        for (final grant in latest.connections)
          grant.id == connection.id
              ? grant.revoked(at: DateTime.now())
              : grant,
      ];
      await ref.read(connectionsCacheProvider).writeConnections(updated);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        latest.copyWith(
          connections: updated,
          disconnectingId: null,
          revokedProvider: connection.provider,
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      final latest = state.value;
      if (latest == null) {
        return;
      }
      state = AsyncData(
        latest.copyWith(
          disconnectingId: null,
          revokeErrorId: connection.id,
        ),
      );
    }
  }
}

final connectionsControllerProvider =
    AsyncNotifierProvider<ConnectionsController, ConnectionsData>(
      ConnectionsController.new,
      retry: (retryCount, error) => null,
    );
