import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/settings/presentation/privacy_screen.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/privacy_harness.dart';
import 'support/settings_fakes.dart';

/// Screen 24 and Flow 8: the deletion window, the consequence dialog, the copy
/// request path, and the events EVT-033 and EVT-034.
void main() {
  Future<void> openDeleteDialog(WidgetTester tester) async {
    final button = find.widgetWithText(UmbraButton, 'Delete account');
    await tester.ensureVisible(button);
    await tester.pumpAndSettle();
    await tester.tap(button);
    await tester.pumpAndSettle();
  }

  UmbraButton buttonWith(WidgetTester tester, String label) =>
      tester.widget<UmbraButton>(find.widgetWithText(UmbraButton, label));

  testWidgets('renders the deletion window and both actions', (tester) async {
    await pumpPrivacyScreen(tester);

    expect(
      find.text(
        'When you delete your account, everything it holds is removed within 30 days.',
      ),
      findsOneWidget,
    );
    expect(find.text('Request a copy'), findsWidgets);
    expect(find.widgetWithText(UmbraButton, 'Delete account'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the confirmation lists the consequences and Cancel decides no', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(tester);
    await openDeleteDialog(tester);

    expect(find.text('Delete your account?'), findsOneWidget);
    for (final consequence in const [
      'Your account and profile',
      'Your shadow and its memories',
      'Your messages',
      'Your action history',
      'Your connections',
      'Your passkeys',
      'All of this is removed within 30 days.',
      'You are signed out on every device and cannot use the account again.',
      'Reports you filed stay as safety cases without your identity.',
      'This cannot be undone.',
    ]) {
      expect(find.text(consequence), findsOneWidget);
    }

    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();

    expect(find.text('Delete your account?'), findsNothing);
    expect(harness.api.deleteCalls, 0);
    expect(harness.events(TelemetryEvents.accountDeletionRequested), isEmpty);
    expect(harness.session.signOutCalls, 0);
  });

  testWidgets('confirming deletes, emits EVT-034, and ends the session', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(tester);
    await openDeleteDialog(tester);

    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pumpAndSettle();

    expect(harness.api.deleteCalls, 1);
    expect(harness.cache.accountDataClears, 1);
    expect(
      harness.events(TelemetryEvents.accountDeletionRequested),
      hasLength(1),
    );
    expect(find.text('Deletion requested'), findsOneWidget);
    expect(harness.session.signOutCalls, 0);

    // The pending notice stays readable, then the session ends and the router
    // sends Welcome.
    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(harness.session.signOutCalls, 1);
  });

  testWidgets('submitting locks both dialog actions until the request lands', (
    tester,
  ) async {
    final api = _PendingDeleteApi();
    await pumpPrivacyScreen(tester, api: api);
    await openDeleteDialog(tester);

    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pump();

    final confirm = buttonWith(tester, 'Delete my account');
    expect(confirm.loading, isTrue);
    expect(confirm.onPressed, isNull);
    expect(
      tester
          .widget<TextButton>(find.widgetWithText(TextButton, 'Cancel'))
          .onPressed,
      isNull,
    );

    api.completer.complete();
    await tester.pumpAndSettle();
    expect(find.text('Deletion requested'), findsOneWidget);
  });

  testWidgets('a failed deletion keeps the account and the dialog retries', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(
      tester,
      api: FakeSettingsApi(deleteFailure: const NetworkFailure()),
    );
    await openDeleteDialog(tester);

    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pumpAndSettle();

    expect(harness.api.deleteCalls, 1);
    expect(
      find.text("We couldn't delete your account. Nothing changed. Try again."),
      findsOneWidget,
    );
    expect(find.text('Delete your account?'), findsOneWidget);
    expect(harness.events(TelemetryEvents.accountDeletionRequested), isEmpty);
    expect(harness.session.signOutCalls, 0);

    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(find.text('Delete your account?'), findsNothing);
  });

  testWidgets('a second confirm retries after a failure', (tester) async {
    final api = FakeSettingsApi(deleteFailure: const NetworkFailure());
    final harness = await pumpPrivacyScreen(tester, api: api);
    await openDeleteDialog(tester);

    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pumpAndSettle();
    expect(api.deleteCalls, 1);

    api.deleteFailure = null;
    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pumpAndSettle();

    expect(api.deleteCalls, 2);
    expect(find.text('Deletion requested'), findsOneWidget);
    expect(
      harness.events(TelemetryEvents.accountDeletionRequested),
      hasLength(1),
    );
  });

  testWidgets('an expired session closes the dialog and offers sign-in', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(
      tester,
      api: FakeSettingsApi(deleteFailure: const UnauthorizedFailure()),
    );
    await openDeleteDialog(tester);

    await tester.tap(find.widgetWithText(UmbraButton, 'Delete my account'));
    await tester.pumpAndSettle();

    expect(find.text('Delete your account?'), findsNothing);
    expect(
      find.text(
        'Your session ended before the request could be sent. Sign in to try again.',
      ),
      findsOneWidget,
    );

    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();
    expect(harness.session.signOutCalls, 1);
  });

  testWidgets('Request a copy opens the contact and emits EVT-033', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(tester);

    final button = find.widgetWithText(UmbraButton, 'Request a copy');
    await tester.ensureVisible(button);
    await tester.tap(button);
    await tester.pumpAndSettle();

    expect(
      harness.launcher.uris.single,
      Uri(scheme: 'mailto', path: 'support@umbra.app'),
    );
    expect(
      find.textContaining('Send the request from the email on your account.'),
      findsOneWidget,
    );
    expect(
      find.textContaining('The privacy team responds within 30 days.'),
      findsOneWidget,
    );
    expect(harness.events(TelemetryEvents.dataCopyRequested), hasLength(1));
  });

  testWidgets('an unavailable contact path still shows the address', (
    tester,
  ) async {
    final launcher = RecordingPrivacyLauncher(opened: false);
    final harness = await pumpPrivacyScreen(tester, launcher: launcher);

    final button = find.widgetWithText(UmbraButton, 'Request a copy');
    await tester.ensureVisible(button);
    await tester.tap(button);
    await tester.pumpAndSettle();

    expect(find.textContaining('write to support@umbra.app'), findsOneWidget);
    expect(harness.events(TelemetryEvents.dataCopyRequested), hasLength(1));
  });

  testWidgets('loading shows the window with both actions disabled', (
    tester,
  ) async {
    final api = _PendingPrivacyApi();
    await pumpPrivacyScreen(tester, api: api, settle: false);

    expect(
      find.text(
        'When you delete your account, everything it holds is removed within 30 days.',
      ),
      findsOneWidget,
    );
    expect(buttonWith(tester, 'Request a copy').onPressed, isNull);
    expect(buttonWith(tester, 'Delete account').onPressed, isNull);

    api.completer.complete(settingsUser());
    await tester.pumpAndSettle();
    expect(buttonWith(tester, 'Request a copy').onPressed, isNotNull);
  });

  testWidgets('a failed account read shows retry and disables Delete', (
    tester,
  ) async {
    await pumpPrivacyScreen(
      tester,
      api: FakeSettingsApi(readFailure: const NetworkFailure()),
      cache: FakeSettingsCache(profile: settingsUser()),
    );

    expect(
      find.text(
        "We couldn't load your account state. Try again before deleting your account.",
      ),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
    expect(buttonWith(tester, 'Delete account').onPressed, isNull);
    expect(buttonWith(tester, 'Request a copy').onPressed, isNotNull);
  });

  testWidgets('offline keeps the copy path and disables Delete', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(
      tester,
      cache: FakeSettingsCache(profile: settingsUser()),
      online: false,
    );

    expect(
      find.text(
        'Deleting your account needs a connection. You can still request a copy.',
      ),
      findsOneWidget,
    );
    expect(buttonWith(tester, 'Delete account').onPressed, isNull);
    expect(buttonWith(tester, 'Request a copy').onPressed, isNotNull);

    await tester.tap(find.widgetWithText(UmbraButton, 'Request a copy'));
    await tester.pumpAndSettle();
    expect(harness.launcher.uris, hasLength(1));
  });

  testWidgets('an already accepted deletion notices and ends the session', (
    tester,
  ) async {
    final harness = await pumpPrivacyScreen(
      tester,
      api: FakeSettingsApi(user: settingsUser(status: 'deleted')),
    );

    expect(find.text('Deletion requested'), findsOneWidget);
    expect(
      find.textContaining('Everything it holds is removed within 30 days.'),
      findsOneWidget,
    );
    expect(find.widgetWithText(UmbraButton, 'Delete account'), findsNothing);

    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(harness.session.signOutCalls, 1);
  });

  testWidgets('the analytics choice stays on this device', (tester) async {
    final cache = FakeSettingsCache();
    await pumpPrivacyScreen(tester, cache: cache);

    await tester.scrollUntilVisible(
      find.text('Analytics on this device'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.byType(Switch));
    await tester.pumpAndSettle();

    expect(cache.consentWrites, 1);
    expect(
      find.text('Analytics preference saved on this device.'),
      findsOneWidget,
    );
  });

  testWidgets('renders at mobile, tablet, and dark device classes', (
    tester,
  ) async {
    for (final entry in <(Size, UmbraDeviceClass, bool)>[
      (const Size(390, 844), UmbraDeviceClass.mobile, false),
      (const Size(390, 844), UmbraDeviceClass.mobile, true),
      (const Size(834, 1112), UmbraDeviceClass.tablet, false),
      (const Size(834, 1112), UmbraDeviceClass.tablet, true),
    ]) {
      await pumpPrivacyScreen(
        tester,
        size: entry.$1,
        deviceClass: entry.$2,
        dark: entry.$3,
      );

      expect(tester.takeException(), isNull);
      expect(find.byType(PrivacyScreen), findsOneWidget);
      expect(
        find.text(
          'When you delete your account, everything it holds is removed within 30 days.',
        ),
        findsOneWidget,
      );
    }
  });
}

class _PendingPrivacyApi extends FakeSettingsApi {
  final completer = Completer<User>();

  @override
  Future<User> currentUser() {
    readCalls++;
    return completer.future;
  }
}

class _PendingDeleteApi extends FakeSettingsApi {
  final completer = Completer<void>();

  @override
  Future<void> deleteAccount() {
    deleteCalls++;
    return completer.future;
  }
}
