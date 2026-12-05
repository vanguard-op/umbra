import 'dart:async';
import 'dart:ui';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/connectivity/connectivity_monitor.dart';
import '../core/offline/offline_providers.dart';
import '../core/telemetry/telemetry_providers.dart';
import '../theme/generated/umbra_tokens.dart';

/// Wires the cross-cutting runtime: telemetry identity and error handlers,
/// device class for crash reports, and the connectivity replay trigger.
///
/// It sits above `MaterialApp` so every route inherits the wiring and the
/// router does not own it.
class AppBootstrap extends ConsumerStatefulWidget {
  const AppBootstrap({super.key, required this.child});

  final Widget child;

  @override
  ConsumerState<AppBootstrap> createState() => _AppBootstrapState();
}

class _AppBootstrapState extends ConsumerState<AppBootstrap> {
  void Function(FlutterErrorDetails)? _previousFlutterError;
  ErrorCallback? _previousPlatformError;

  @override
  void initState() {
    super.initState();
    final telemetry = ref.read(telemetryClientProvider);
    unawaited(telemetry.initialize());

    _previousFlutterError = FlutterError.onError;
    _previousPlatformError = PlatformDispatcher.instance.onError;

    FlutterError.onError = (details) {
      _previousFlutterError?.call(details);
      ref
          .read(errorReporterProvider)
          .reportUnhandled(
            details.exception,
            details.stack ?? StackTrace.current,
            route: _currentRoute(),
          );
    };
    PlatformDispatcher.instance.onError = (error, stack) {
      ref.read(errorReporterProvider).reportCrash(error, stack);
      return _previousPlatformError?.call(error, stack) ?? true;
    };

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) {
        return;
      }
      if (ref.read(isOnlineProvider) ?? false) {
        unawaited(ref.read(outboxReplayProvider.notifier).replay());
      }
    });
  }

  @override
  void dispose() {
    FlutterError.onError = _previousFlutterError;
    PlatformDispatcher.instance.onError = _previousPlatformError;
    super.dispose();
  }

  String? _currentRoute() {
    return GoRouter.maybeOf(context)
        ?.routerDelegate
        .currentConfiguration
        .uri
        .path;
  }

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    ref
        .read(errorReporterProvider)
        .setDeviceClass(umbraDeviceClassForWidth(width).name);

    ref.listen(telemetryUserProvider, (previous, next) {
      ref.read(telemetryClientProvider).identify(next);
    });

    ref.listen(connectivityStatusProvider, (previous, next) {
      final cameOnline =
          next.value == ConnectivityStatus.online &&
          previous?.value != ConnectivityStatus.online;
      if (cameOnline) {
        unawaited(ref.read(outboxReplayProvider.notifier).replay());
      }
    });

    return widget.child;
  }
}
