import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/storage/outbox_store.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/friends/presentation/friend_groups_screen.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';
import 'package:umbra/features/friends/presentation/group_editor_screen.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'friends_fakes.dart';

/// The injected dependency set Screens 9-11 read in widget tests.
class FriendsTestRig {
  FriendsTestRig({
    FakeFriendsApi? api,
    FakeFriendsCache? cache,
    FriendsMemoryOutboxStore? outbox,
    this.telemetry,
    this.online = true,
    this.inviteBase = 'https://test.umbra.app/invite',
  }) : api = api ?? FakeFriendsApi(),
       cache = cache ?? FakeFriendsCache(),
       outbox = outbox ?? FriendsMemoryOutboxStore();

  final FakeFriendsApi api;
  final FakeFriendsCache cache;
  final FriendsMemoryOutboxStore outbox;
  final TelemetryClient? telemetry;
  final bool online;
  final String inviteBase;

  List<Override> get overrides => [
    friendsApiProvider.overrideWithValue(api),
    friendsCacheProvider.overrideWithValue(cache),
    friendsNowProvider.overrideWithValue(friendsTestNow),
    isOnlineProvider.overrideWithValue(online),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
    inviteLinkBaseProvider.overrideWithValue(inviteBase),
    outboxStoreProvider.overrideWithValue(outbox),
    if (telemetry != null)
      telemetryClientProvider.overrideWithValue(telemetry!),
  ];
}

/// The outbox store the friends tests drive without platform storage.
class FriendsMemoryOutboxStore implements OutboxStore {
  List<OutboxEntry> entries = [];

  @override
  Future<List<OutboxEntry>> read() async => List.of(entries);

  @override
  Future<void> write(List<OutboxEntry> entries) async {
    this.entries = List.of(entries);
  }
}

const Size friendsMobileSize = Size(390, 844);
const Size friendsTabletSize = Size(834, 1112);

/// Builds the signed-in friends routes around a real `GoRouter`.
Widget buildFriendsApp({
  required List<Override> overrides,
  String initialLocation = '/friends/requests',
  Brightness brightness = Brightness.light,
  Widget? friendsLanding,
}) {
  final router = GoRouter(
    initialLocation: initialLocation,
    routes: [
      GoRoute(
        path: '/friends',
        builder: (context, state) =>
            friendsLanding ?? const Scaffold(body: SizedBox.shrink()),
      ),
      GoRoute(
        path: '/friends/requests',
        builder: (context, state) => const FriendRequestsScreen(),
      ),
      GoRoute(
        path: '/friends/invite',
        builder: (context, state) => const InviteFriendScreen(),
      ),
      GoRoute(
        path: '/friends/groups',
        builder: (context, state) => const FriendGroupsScreen(),
        routes: [
          GoRoute(
            path: ':groupId',
            builder: (context, state) => GroupEditorScreen(
              groupId: state.pathParameters['groupId'] ?? '',
            ),
          ),
        ],
      ),
    ],
  );

  return ProviderScope(
    overrides: overrides,
    child: LayoutBuilder(
      builder: (context, constraints) {
        final deviceClass = umbraDeviceClassForWidth(constraints.maxWidth);
        return MaterialApp.router(
          routerConfig: router,
          theme: UmbraTheme.light(deviceClass),
          darkTheme: UmbraTheme.dark(deviceClass),
          themeMode: brightness == Brightness.dark
              ? ThemeMode.dark
              : ThemeMode.light,
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          locale: const Locale('en', 'US'),
          debugShowCheckedModeBanner: false,
        );
      },
    ),
  );
}

/// Pumps at a declared device width and restores the test view afterwards.
Future<void> pumpFriendsApp(
  WidgetTester tester,
  Widget app, {
  Size? size,
}) async {
  if (size != null) {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }
  await tester.pumpWidget(app);
}

/// A platform clipboard stand-in so copy success and failure stay deterministic.
class ClipboardProbe {
  String? lastText;
  bool fail = false;

  Future<Object?> handle(MethodCall call) async {
    if (call.method == 'Clipboard.setData') {
      if (fail) {
        throw PlatformException(code: 'unavailable');
      }
      final arguments = call.arguments as Map<Object?, Object?>;
      lastText = arguments['text'] as String?;
      return null;
    }
    return null;
  }

  void install() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, handle);
    addTearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(SystemChannels.platform, null);
    });
  }
}

/// A platform share-sheet stand-in; the default simulates a device with none.
class ShareProbe {
  ShareProbe({this.unsupported = true});

  bool unsupported;
  String? lastText;

  void install() {
    const channel = MethodChannel('dev.fluttercommunity.plus/share');
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
          if (call.method == 'share') {
            final arguments = call.arguments as Map<Object?, Object?>;
            lastText = arguments['text'] as String?;
            return unsupported ? null : 'success';
          }
          return null;
        });
    addTearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, null);
    });
  }
}
