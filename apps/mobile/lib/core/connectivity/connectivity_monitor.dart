import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Reachability as the app cares about it: a connection exists, not whether
/// the API is healthy.
enum ConnectivityStatus { online, offline }

/// Wraps the platform reachability stream so tests can inject their own.
class ConnectivityMonitor {
  ConnectivityMonitor({Connectivity? connectivity})
    : _connectivity = connectivity ?? Connectivity();

  final Connectivity _connectivity;

  Stream<ConnectivityStatus> get statuses async* {
    yield _map(await _connectivity.checkConnectivity());
    yield* _connectivity.onConnectivityChanged.map(_map);
  }

  ConnectivityStatus _map(List<ConnectivityResult> results) {
    final connected = results.any(
      (result) => result != ConnectivityResult.none,
    );
    return connected ? ConnectivityStatus.online : ConnectivityStatus.offline;
  }
}

final connectivityMonitorProvider = Provider<ConnectivityMonitor>(
  (ref) => ConnectivityMonitor(),
);

final connectivityStatusProvider = StreamProvider<ConnectivityStatus>((ref) {
  return ref.watch(connectivityMonitorProvider).statuses;
});

/// True once the platform reports a connection; null while the first check runs.
final isOnlineProvider = Provider<bool?>((ref) {
  final status = ref.watch(connectivityStatusProvider).value;
  if (status == ConnectivityStatus.online) {
    return true;
  }
  if (status == ConnectivityStatus.offline) {
    return false;
  }
  return null;
});
