import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/settings/data/settings_models.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';
import 'package:umbra/features/settings/presentation/settings_screen.dart';
import 'package:umbra/features/settings/presentation/widgets/settings_value_field.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/screen_harness.dart';
import 'support/settings_fakes.dart';

void main() {
  testWidgets('renders the profile block and control paths', (tester) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi());

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
    expect(find.text('dana@example.com'), findsOneWidget);
    expect(find.text('Policy'), findsOneWidget);
    expect(find.text('Shadow memory'), findsOneWidget);
    expect(find.text('Privacy and data'), findsOneWidget);
    expect(find.text('Connections'), findsOneWidget);
    expect(find.text('Notifications'), findsOneWidget);
    expect(find.text('Registered devices'), findsOneWidget);
  });

  testWidgets('the profile and notifications own separate cards', (
    tester,
  ) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi());

    final profileHeading = find.text('Your profile');
    final notificationHeading = find.text('Notifications');
    final profileCard = find
        .ancestor(of: profileHeading, matching: find.byType(UmbraSurface))
        .first;
    final notificationCard = find
        .ancestor(of: notificationHeading, matching: find.byType(UmbraSurface))
        .first;

    // Two distinct surfaces, not one card split by a divider (Screen 18
    // Visual Focus, Design note).
    expect(
      identical(tester.element(profileCard), tester.element(notificationCard)),
      isFalse,
    );
    expect(
      find.descendant(
        of: notificationCard,
        matching: find.text('Your profile'),
      ),
      findsNothing,
    );
    expect(
      tester.getRect(profileCard).bottom,
      lessThan(tester.getRect(notificationCard).top),
    );

    // Each card carries the save action for the fields it owns.
    expect(
      find.descendant(
        of: profileCard,
        matching: find.widgetWithText(UmbraButton, 'Save profile'),
      ),
      findsOneWidget,
    );
    expect(
      find.descendant(
        of: notificationCard,
        matching: find.widgetWithText(UmbraButton, 'Save notifications'),
      ),
      findsOneWidget,
    );
  });

  testWidgets('saves at every device class in both themes', (tester) async {
    for (final entry in <(Size, UmbraDeviceClass, bool)>[
      (const Size(390, 844), UmbraDeviceClass.mobile, false),
      (const Size(390, 844), UmbraDeviceClass.mobile, true),
      (const Size(600, 900), UmbraDeviceClass.phablet, false),
      (const Size(600, 900), UmbraDeviceClass.phablet, true),
      (const Size(834, 1112), UmbraDeviceClass.tablet, false),
      (const Size(834, 1112), UmbraDeviceClass.tablet, true),
      (const Size(1280, 900), UmbraDeviceClass.desktop, false),
      (const Size(1280, 900), UmbraDeviceClass.desktop, true),
    ]) {
      await pumpSettingsScreen(
        tester,
        api: FakeSettingsApi(),
        size: entry.$1,
        deviceClass: entry.$2,
        dark: entry.$3,
      );

      expect(tester.takeException(), isNull);
      expect(find.text('Your profile'), findsOneWidget);
      expect(find.text('Notifications'), findsOneWidget);
      expect(find.text('Save profile'), findsOneWidget);
      expect(find.text('Save notifications'), findsOneWidget);
    }
  });

  testWidgets('saving the profile sends the draft and confirms', (
    tester,
  ) async {
    final api = FakeSettingsApi();
    await pumpSettingsScreen(tester, api: api);

    await tester.enterText(find.byType(TextField).first, 'Dana Updated');
    await tester.scrollUntilVisible(
      find.text('Save profile'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save profile'));
    await tester.pumpAndSettle();

    expect(api.lastDisplayName, 'Dana Updated');
    expect(find.text('Profile saved.'), findsOneWidget);
  });

  testWidgets('an empty display name marks the field and disables Save', (
    tester,
  ) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi());

    await tester.enterText(find.byType(TextField).first, '');
    await tester.pump();

    expect(find.text('Enter the name friends will see.'), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save profile'))
          .onPressed,
      isNull,
    );
  });

  testWidgets('offline shows cached values and disables the save', (
    tester,
  ) async {
    final cache = FakeSettingsCache(profile: settingsUser());
    await pumpSettingsScreen(tester, cache: cache, online: false);

    expect(
      find.text(
        'Showing the values from your last visit. Changes cannot save until you reconnect.',
      ),
      findsOneWidget,
    );
    expect(
      tester.widget<TextField>(find.byType(TextField).first).readOnly,
      isTrue,
    );
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save profile'))
          .onPressed,
      isNull,
    );
  });

  testWidgets('a failed settings read stays inline with a retry', (
    tester,
  ) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(readFailure: const NetworkFailure()),
      cache: FakeSettingsCache(profile: settingsUser()),
    );

    expect(
      find.text(
        'Settings could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
  });

  testWidgets('the privacy link opens /settings/privacy', (tester) async {
    final router = GoRouter(
      initialLocation: '/settings',
      routes: [
        GoRoute(
          path: '/settings',
          builder: (context, state) => const SettingsScreen(),
        ),
        GoRoute(
          path: '/settings/privacy',
          builder: (context, state) =>
              const Scaffold(body: Text('Privacy and Data destination')),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          settingsApiProvider.overrideWithValue(FakeSettingsApi()),
          settingsCacheProvider.overrideWithValue(FakeSettingsCache()),
          settingsTimeZonesProvider.overrideWithValue(const [
            'Etc/UTC',
            'Europe/London',
          ]),
          isOnlineProvider.overrideWithValue(true),
          sessionStateProvider.overrideWithValue(
            AsyncData<SessionState>(SignedIn(settingsUser())),
          ),
        ],
        child: MaterialApp.router(
          routerConfig: router,
          theme: UmbraTheme.light(UmbraDeviceClass.mobile),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Privacy and data'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Privacy and data'));
    await tester.pumpAndSettle();

    expect(find.text('Privacy and Data destination'), findsOneWidget);
    // A push is an imperative match, so the matched location names the
    // destination while the root uri still reflects /settings.
    expect(
      router.routerDelegate.currentConfiguration.matches.last.matchedLocation,
      '/settings/privacy',
    );
  });

  testWidgets('the time zone picker updates the profile draft', (tester) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi());

    await tester.scrollUntilVisible(
      find.text('UTC'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('UTC'));
    await tester.pumpAndSettle();

    expect(find.text('Choose a time zone'), findsOneWidget);
    await tester.tap(find.text('Europe/London'));
    await tester.pumpAndSettle();

    expect(find.text('Europe/London'), findsOneWidget);
  });

  testWidgets('picking a language updates the profile draft', (tester) async {
    final api = FakeSettingsApi();
    await pumpSettingsScreen(tester, api: api);

    await tester.tap(
      find.byWidgetPredicate(
        (widget) =>
            widget is SettingsValueField &&
            widget.controller.text == 'English (US)',
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('English (UK)'), findsOneWidget);
    await tester.tap(find.text('English (UK)'));
    await tester.pumpAndSettle();

    expect(
      tester
          .widget<SettingsValueField>(
            find.byWidgetPredicate(
              (widget) =>
                  widget is SettingsValueField &&
                  widget.controller.text == 'English (UK)',
            ),
          )
          .controller
          .text,
      'English (UK)',
    );

    await tester.tap(find.widgetWithText(UmbraButton, 'Save profile'));
    await tester.pumpAndSettle();
    expect(api.lastLocale, 'en-GB');
  });

  testWidgets('loading shows profile skeletons and a disabled save', (
    tester,
  ) async {
    final api = _PendingSettingsApi();
    await pumpSettingsScreen(tester, api: api, settle: false);

    expect(find.bySemanticsLabel('Loading settings'), findsOneWidget);
    expect(find.byType(UmbraSkeleton), findsWidgets);
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save profile'))
          .onPressed,
      isNull,
    );

    api.completer.complete(settingsUser());
    await tester.pumpAndSettle();
  });

  testWidgets('tablet width composes profile beside notifications', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1024, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(),
      deviceClass: UmbraDeviceClass.tablet,
    );

    final profile = tester.getTopLeft(find.text('Your profile'));
    final notifications = tester.getTopLeft(find.text('Notifications'));
    expect(profile.dx, lessThan(notifications.dx));
    expect(profile.dy, notifications.dy);
    expect(find.byType(SettingsScreen), findsOneWidget);
  });

  testWidgets('renders the settings canvas in dark mode', (tester) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi(), dark: true);

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('notification defaults render when no preference is saved', (
    tester,
  ) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi(notification: null));

    expect(
      find.text(
        "You haven't set a digest yet. These defaults apply until you save.",
      ),
      findsOneWidget,
    );
    expect(find.text('09:00'), findsOneWidget);
    expect(find.text('Push'), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, 'Save notifications'),
          )
          .onPressed,
      isNotNull,
    );
  });

  testWidgets('picking a digest hour updates the notification draft', (
    tester,
  ) async {
    final api = FakeSettingsApi(notification: settingsPreference());
    await pumpSettingsScreen(tester, api: api);

    final digestField = find.byWidgetPredicate(
      (widget) =>
          widget is SettingsValueField && widget.controller.text == '09:00',
    );
    await tester.ensureVisible(digestField);
    await tester.pumpAndSettle();
    await tester.tap(digestField);
    await tester.pumpAndSettle();

    expect(find.text('01:00'), findsOneWidget);
    await tester.tap(find.text('01:00'));
    await tester.pumpAndSettle();

    expect(
      find.byWidgetPredicate(
        (widget) =>
            widget is SettingsValueField && widget.controller.text == '01:00',
      ),
      findsOneWidget,
    );

    await tester.scrollUntilVisible(
      find.text('Save notifications'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save notifications'));
    await tester.pumpAndSettle();
    expect(api.lastSavedNotification?.digestHour, 1);
  });

  testWidgets('equal quiet times show that no window applies', (tester) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(
        notification: settingsPreference(
          quietStart: '22:00',
          quietEnd: '22:00',
        ),
      ),
    );

    expect(
      find.text('Start and end match, so no quiet window applies.'),
      findsOneWidget,
    );
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, 'Save notifications'),
          )
          .onPressed,
      isNotNull,
    );
  });

  testWidgets('an overnight quiet window is called out', (tester) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(
        notification: settingsPreference(
          quietStart: '22:00',
          quietEnd: '07:00',
        ),
      ),
    );

    expect(
      find.text('Quiet hours run overnight and end the next day.'),
      findsOneWidget,
    );
  });

  testWidgets('quiet hours offer pickers and a no-quiet option', (
    tester,
  ) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(
        notification: settingsPreference(
          quietStart: '22:00',
          quietEnd: '07:00',
        ),
      ),
    );

    // Times are chosen, never typed: no free-typed Starts or Ends field.
    expect(
      find.byWidgetPredicate(
        (widget) =>
            widget is TextField &&
            (widget.decoration?.labelText == 'Starts' ||
                widget.decoration?.labelText == 'Ends'),
      ),
      findsNothing,
    );
    expect(find.text('22:00'), findsOneWidget);
    expect(find.text('07:00'), findsOneWidget);

    await tester.ensureVisible(find.text('No quiet hours'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('No quiet hours'));
    await tester.pumpAndSettle();

    expect(find.text('No quiet window applies.'), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, 'Save notifications'),
          )
          .onPressed,
      isNotNull,
    );
  });

  testWidgets('saving notifications shows progress and then confirms', (
    tester,
  ) async {
    final api = _PendingNotificationWriteApi();
    await pumpSettingsScreen(tester, api: api);

    await tester.scrollUntilVisible(
      find.text('Save notifications'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save notifications'));
    await tester.pump();

    final saving = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, 'Save notifications'),
    );
    expect(saving.loading, isTrue);

    api.completer.complete(settingsPreference(digestHour: 9));
    await tester.pumpAndSettle();

    expect(api.notificationWriteCalls, 1);
    expect(api.lastSavedNotification?.channels, 'push');
    expect(find.text('Notification settings saved.'), findsOneWidget);
  });

  testWidgets('a failed notification save stays inline', (tester) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(notificationWriteFailure: const NetworkFailure()),
    );

    await tester.scrollUntilVisible(
      find.text('Save notifications'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save notifications'));
    await tester.pumpAndSettle();

    expect(
      find.text('Your notification settings could not be saved.'),
      findsOneWidget,
    );
  });

  testWidgets('a failed notification read keeps the profile usable', (
    tester,
  ) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(notificationReadFailure: const NetworkFailure()),
    );

    expect(find.text('Notification settings could not load.'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
  });

  testWidgets('the device section loads skeleton rows', (tester) async {
    final api = _PendingPasskeysApi();
    await pumpSettingsScreen(tester, api: api, settle: false);
    await tester.pump();
    await tester.pump();
    await tester.pump();

    expect(find.bySemanticsLabel('Loading registered devices'), findsOneWidget);

    api.completer.complete(const PasskeyCredentialPage(items: []));
    await tester.pumpAndSettle();
  });

  testWidgets('an empty device list explains the email-code fallback', (
    tester,
  ) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi(passkeys: const []));

    expect(find.text('No device registered'), findsOneWidget);
    expect(
      find.text('Sign-in uses a one-time email code until you add a passkey.'),
      findsOneWidget,
    );
  });

  testWidgets('a failed device read stays inline with a retry', (tester) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(passkeysReadFailure: const NetworkFailure()),
    );

    expect(find.text('Registered devices could not load.'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
  });

  testWidgets('a never-used passkey shows its registration time', (
    tester,
  ) async {
    final passkey = settingsPasskey(
      createdAt: DateTime.utc(2026, 2, 1, 9),
      lastUsedAt: DateTime.utc(2026, 2, 1, 9),
    );
    await pumpSettingsScreen(tester, api: FakeSettingsApi(passkeys: [passkey]));

    expect(find.textContaining('Never used. Registered'), findsOneWidget);
  });

  testWidgets('removing a device confirms and drops the row', (tester) async {
    final api = FakeSettingsApi(
      passkeys: [
        settingsPasskey(
          id: 'passkey-1',
          createdAt: DateTime.utc(2026, 2, 1, 9),
          lastUsedAt: DateTime.utc(2026, 3, 1, 9),
        ),
      ],
    );
    await pumpSettingsScreen(tester, api: api);

    await tester.scrollUntilVisible(
      find.byTooltip('Remove device'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.byTooltip('Remove device'));
    await tester.pumpAndSettle();

    expect(find.text('Remove this device?'), findsOneWidget);
    await tester.tap(find.text('Remove device'));
    await tester.pumpAndSettle();

    expect(api.passkeyRemoveCalls, 1);
    expect(api.lastRemovedPasskeyId, 'passkey-1');
    expect(find.text('Device removed.'), findsOneWidget);
    expect(find.text('No device registered'), findsOneWidget);
  });

  testWidgets('offline device and notification reads are read-only', (
    tester,
  ) async {
    final cache = FakeSettingsCache(
      profile: settingsUser(),
      notification: settingsPreference(quietStart: '22:00', quietEnd: '07:00'),
      passkeys: [settingsPasskey()],
    );
    await pumpSettingsScreen(tester, cache: cache, online: false);

    expect(find.textContaining('Never used. Registered'), findsOneWidget);
    expect(find.byTooltip('Remove device'), findsNothing);
    await tester.ensureVisible(find.text('22:00'));
    await tester.tap(find.text('22:00'));
    await tester.pumpAndSettle();
    expect(find.byType(TimePickerDialog), findsNothing);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, 'Save notifications'),
          )
          .onPressed,
      isNull,
    );
  });
}

class _PendingSettingsApi extends FakeSettingsApi {
  final completer = Completer<User>();

  @override
  Future<User> currentUser() => completer.future;
}

class _PendingNotificationWriteApi extends FakeSettingsApi {
  final completer = Completer<NotificationPreference>();

  @override
  Future<NotificationPreference> putNotificationPreference({
    required int digestHour,
    required String channels,
    String? quietStart,
    String? quietEnd,
  }) {
    notificationWriteCalls++;
    final saved = NotificationPreference(
      digestHour: digestHour,
      channels: channels,
      quietStart: quietStart,
      quietEnd: quietEnd,
    );
    lastSavedNotification = saved;
    return completer.future;
  }
}

class _PendingPasskeysApi extends FakeSettingsApi {
  final completer = Completer<PasskeyCredentialPage>();

  @override
  Future<PasskeyCredentialPage> listPasskeys({String? cursor, int? limit}) {
    passkeyReadCalls++;
    return completer.future;
  }
}
